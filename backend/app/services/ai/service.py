"""AI writing assist: provider fallback, health marking, per-user rate limit.

State (unhealthy markers, rate-limit windows) is in-memory per process, which is fine
for the single-instance deploy. Never log keys, document text or upstream bodies.
"""
import asyncio
import logging
import re
import time
from datetime import UTC, datetime, timedelta
from collections import defaultdict, deque

import httpx
import markdown
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import AIInputTooLarge, AINotConfigured, AIRateLimited, AIUnavailable
from app.core.sanitize import sanitize_html
from app.models import User
from app.services import access
from app.services.ai.prompts import build_messages
from app.services.ai.providers import Provider, ProviderError, configured_providers

logger = logging.getLogger("ajaia.ai")

UNHEALTHY_SECONDS = 5 * 60
RATE_WINDOW_SECONDS = 60
_UNHEALTHY_STATUSES = {401, 402, 403}
NOT_CONFIGURED_REASON = "AI features are not configured"

_unhealthy_until: dict[str, float] = {}
_user_calls: dict[int, deque[float]] = defaultdict(deque)
# Global per-process daily cap (UTC day): protects the free provider quotas.
_daily = {"day": None, "count": 0}
# Test hook: an httpx transport (e.g. httpx.MockTransport) used for all provider calls.
transport: httpx.AsyncBaseTransport | None = None


def reset_state() -> None:
    _unhealthy_until.clear()
    _user_calls.clear()
    _daily.update(day=None, count=0)


def status() -> dict:
    providers = configured_providers(get_settings())
    return {
        "available": bool(providers),
        "providers": [p.name for p in providers],
        "reason": None if providers else NOT_CONFIGURED_REASON,
    }


def _check_rate_limit(user_id: int, limit: int, daily_limit: int) -> None:
    now = time.monotonic()
    calls = _user_calls[user_id]
    while calls and now - calls[0] >= RATE_WINDOW_SECONDS:
        calls.popleft()
    if len(calls) >= limit:
        retry_after = int(RATE_WINDOW_SECONDS - (now - calls[0])) + 1
        raise AIRateLimited(details={"retry_after_seconds": retry_after})

    utc_now = datetime.now(UTC)
    if _daily["day"] != utc_now.date():
        _daily.update(day=utc_now.date(), count=0)
    if _daily["count"] >= daily_limit:
        midnight = datetime.combine(utc_now.date() + timedelta(days=1), datetime.min.time(), tzinfo=UTC)
        raise AIRateLimited(
            "AI assist has reached its daily limit for this server. Please try again tomorrow.",
            details={"scope": "daily", "retry_after_seconds": int((midnight - utc_now).total_seconds()) + 1},
        )
    calls.append(now)
    _daily["count"] += 1


def _is_unhealthy(name: str) -> bool:
    until = _unhealthy_until.get(name)
    if until is None:
        return False
    if time.monotonic() >= until:
        del _unhealthy_until[name]
        return False
    return True


_FENCE = re.compile(r"^\s*```[a-zA-Z]*\s*\n(.*?)\n\s*```\s*$", re.DOTALL)


_THINK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _to_html(md_text: str) -> str:
    md_text = _THINK.sub("", md_text).strip()  # reasoning models may inline their thoughts
    fenced = _FENCE.match(md_text)
    if fenced:  # models sometimes wrap the whole answer in ```markdown
        md_text = fenced.group(1)
    return sanitize_html(markdown.markdown(md_text.strip()))


async def _call(provider: Provider, messages: list[dict[str, str]], timeout: float) -> str:
    return await provider.complete(messages, timeout=timeout, transport=transport)


async def assist(session: AsyncSession, user: User, document_id: int, action: str, text: str) -> dict:
    await access.require_read(session, document_id, user)
    user_id = user.id  # read before rollback: rollback expires loaded instances
    # Release the DB connection before the (slow) upstream call; nothing is written here.
    await session.rollback()

    settings = get_settings()
    providers = configured_providers(settings)
    if not providers:
        raise AINotConfigured()
    if len(text) > settings.ai_max_input_chars:
        raise AIInputTooLarge(details={"max_chars": settings.ai_max_input_chars, "chars": len(text)})
    _check_rate_limit(user_id, settings.ai_rate_limit_per_minute, settings.ai_daily_limit)

    messages = build_messages(action, text)
    reasons: dict[str, str] = {}
    for provider in providers:
        if _is_unhealthy(provider.name):
            reasons[provider.name] = "temporarily disabled (key or credits problem)"
            continue
        try:
            output = await _call(provider, messages, settings.ai_timeout_seconds)
        except ProviderError as exc:
            logger.warning("AI provider %s failed: status=%s reason=%s", provider.name, exc.status, exc.reason)
            if exc.status in _UNHEALTHY_STATUSES:
                _unhealthy_until[provider.name] = time.monotonic() + UNHEALTHY_SECONDS
            reasons[provider.name] = exc.reason
            continue
        html = await asyncio.to_thread(_to_html, output)
        if not html.strip():
            logger.warning("AI provider %s failed: status=200 reason=empty after sanitize", provider.name)
            reasons[provider.name] = "empty response"
            continue
        logger.info("AI provider %s ok: action=%s", provider.name, action)
        return {"html": html, "provider": provider.name, "model": provider.model}

    raise AIUnavailable(details={"reasons": reasons})
