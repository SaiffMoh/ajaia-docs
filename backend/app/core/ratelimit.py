"""In-memory sliding-window rate limiter (per process; resets on restart).

Good enough for the single-instance deploy; a multi-instance deploy would need Redis or similar.
"""
import math
import time
from collections import defaultdict, deque

from starlette.requests import Request

from app.core.errors import RateLimited

_hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def hit(bucket: str, key: str, *, limit: int, window_seconds: float) -> None:
    """Record one attempt for (bucket, key); raise RateLimited if the window is already full."""
    now = time.monotonic()
    calls = _hits[(bucket, key)]
    while calls and now - calls[0] >= window_seconds:
        calls.popleft()
    if len(calls) >= limit:
        retry_after = max(1, math.ceil(window_seconds - (now - calls[0])))
        raise RateLimited(details={"retry_after_seconds": retry_after})
    calls.append(now)


def reset() -> None:
    _hits.clear()


def client_ip(request: Request) -> str:
    """First X-Forwarded-For hop (Render's proxy sets it), else the socket peer.

    The header is client-controlled when not behind a proxy; acceptable for this deploy (documented).
    """
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"
