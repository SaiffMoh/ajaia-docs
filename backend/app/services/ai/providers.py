"""OpenAI-compatible chat-completions providers over httpx."""
from dataclasses import dataclass, field

import httpx

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
MAX_OUTPUT_TOKENS = 800


class ProviderError(Exception):
    """A provider call failed. `reason` is user-safe; `status` is the upstream HTTP status if any."""

    def __init__(self, reason: str, status: int | None = None):
        super().__init__(reason)
        self.reason = reason
        self.status = status


_STATUS_REASONS = {
    401: "invalid API key",
    402: "out of credits",
    403: "access denied",
    404: "model unavailable",
    429: "rate limited",
}


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    api_key: str = field(repr=False)
    model: str
    extra_headers: dict[str, str] = field(default_factory=dict)
    extra_body: dict = field(default_factory=dict)

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        timeout: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> str:
        headers = {"Authorization": f"Bearer {self.api_key}", **self.extra_headers}
        body = {"model": self.model, "messages": messages, "temperature": 0.3, "max_tokens": MAX_OUTPUT_TOKENS}
        body.update(self.extra_body)
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=timeout, transport=transport) as client:
                res = await client.post("/chat/completions", json=body, headers=headers)
        except httpx.TimeoutException as exc:
            raise ProviderError("timed out") from exc
        except httpx.HTTPError as exc:
            raise ProviderError("network error") from exc

        if res.status_code != 200:
            if res.status_code >= 500:
                reason = "provider error"
            else:
                reason = _STATUS_REASONS.get(res.status_code, "request rejected")
            raise ProviderError(reason, res.status_code)
        try:
            content = res.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError("invalid response", res.status_code) from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("empty response", res.status_code)
        return content


def configured_providers(settings) -> list[Provider]:
    """Providers with a key, in fallback order: OpenRouter, then Groq."""
    providers: list[Provider] = []
    if settings.openrouter_api_key and settings.openrouter_api_key.strip():
        providers.append(
            Provider(
                name="openrouter",
                base_url=OPENROUTER_BASE_URL,
                api_key=settings.openrouter_api_key.strip(),
                model=settings.openrouter_model,
                extra_headers={"HTTP-Referer": "https://ajaia-docs.local", "X-Title": "Ajaia Docs"},
            )
        )
    if settings.groq_api_key and settings.groq_api_key.strip():
        # gpt-oss models reason before answering; keep that cheap so the answer fits max_tokens.
        extra = {"reasoning_effort": "low"} if "gpt-oss" in settings.groq_model else {}
        providers.append(
            Provider(
                name="groq",
                base_url=GROQ_BASE_URL,
                api_key=settings.groq_api_key.strip(),
                model=settings.groq_model,
                extra_body=extra,
            )
        )
    return providers
