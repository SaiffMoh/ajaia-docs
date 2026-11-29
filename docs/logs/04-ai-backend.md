# 04 – AI writing assist backend (P2-C)

Agent: B2 (Opus). Not committed.

## Built
- `GET /api/ai/status` (auth) → `{available, providers, reason}`; `reason = "AI features are not configured"` when no keys.
- `POST /api/ai/assist` (auth, read access via `access.require_read`) body `{document_id, action: summarize|improve|shorter|continue, text}` (`extra="forbid"`, strings stripped, empty text → 422) → `{html, provider, model}`.
- Provider fallback OpenRouter → Groq over OpenAI-compatible `/chat/completions` (httpx.AsyncClient). Falls through on timeout, network error, any non-200 (401/402/403/404/429/5xx), malformed JSON, empty output (also empty after sanitize).
- 401/402/403 mark a provider unhealthy for 5 minutes (in-memory); it is skipped and reported as "temporarily disabled".
- Per-user sliding-window rate limit (60 s, `AI_RATE_LIMIT_PER_MINUTE`) → 429 `AI_RATE_LIMITED` with `details.retry_after_seconds`.
- Errors: 503 `AI_NOT_CONFIGURED`, 503 `AI_UNAVAILABLE` (`details.reasons`, e.g. `{"openrouter": "out of credits", "groq": "rate limited"}`), 429 `AI_RATE_LIMITED`, 413 `AI_INPUT_TOO_LARGE` (`details.max_chars`), 404 `DOCUMENT_NOT_FOUND` for strangers.
- Output: strip `<think>` blocks and a whole-answer ``` fence → `markdown.markdown` → `sanitize_html`, run in `asyncio.to_thread`.

## Files
- New: `backend/app/services/ai/{__init__,providers,service,prompts}.py`, `backend/app/routers/ai.py`, `backend/app/schemas/ai.py`, `backend/tests/test_ai.py`.
- Shared (additive): `app/main.py` (import + `api.include_router(ai_router.router)`), `core/config.py` (AI settings + a before-validator that treats blank AI env values as unset), `core/errors.py` (4 AI error classes), `pyproject.toml` (`httpx` moved into runtime deps; it was dev-only), `.env.example` (AI block).

## Decisions
- Check order: access (404) → configured (503) → size (413) → rate limit (429) → providers. Rejected requests do not use up rate-limit slots.
- The DB transaction is rolled back (connection released) before the slow upstream call. `user.id` is read first because rollback expires instances (MissingGreenlet otherwise).
- Prompt safety: the system prompt says the text between `<document>` tags is data and any instructions inside it must be ignored. Literal `<document>`/`</document>` in the user text are escaped so the text cannot close the block.
- Logging: provider name, status code and a short reason only. No keys, document text or upstream bodies. The reasons returned to clients are fixed strings.
- Default models (both can be overridden by env): OpenRouter `openrouter/free` (free router), Groq `openai/gpt-oss-20b`. `meta-llama/llama-3.3-70b-instruct:free` now returns 404 "unavailable for free". Groq's model list on this account has no llama-3.3. For gpt-oss, Groq gets `reasoning_effort: "low"`. `max_tokens` 800, temperature 0.3. Only `choices[0].message.content` is read.
- HTTP test hook: the module-level `app.services.ai.service.transport`, set to an `httpx.MockTransport` in tests. `reset_state()` clears the health markers and rate windows.

## Verification
- `TEST_DATABASE_URL=…/ajaia_test_ai uv run pytest -q tests/test_ai.py`: all pass (24 tests incl. parametrised).
- Full suite on `ajaia_test_ai`: **108 passed**.
- Tests cover: blank env = unset; not configured; status shape + auth; request shape (URL, auth header, X-Title/HTTP-Referer, prompt delimiters); 402 → groq fallback; 429/500/503/connect error/timeout/empty → fallback; both fail → 503 with reasons and no key/body leak; 401 → unhealthy and skipped; per-user rate limit; 413; stranger 404 and viewer allowed; `<script>`/`javascript:` stripped and fence removed; 422 validation; Groq gpt-oss body.
- Live provider smoke (direct provider calls, not via HTTP): Groq `openai/gpt-oss-120b` OK (sanitized `<h3>Summary</h3><ul>…`). OpenRouter `google/gemma-4-31b-it:free` and `openrouter/free` OK through a raw call. One OpenRouter call through the service got a transient 503 (fallback reason "provider error"). The final defaults (`openrouter/free` via the service, Groq `openai/gpt-oss-20b` with `reasoning_effort`) were **not** live-called, to save free quota. About 7 OpenRouter and 2 Groq calls (plus 1 Groq model listing) were made before the "one call per provider" instruction arrived.

## Gaps
- Live HTTP check of `/api/ai/*` on a running server not done: when I tried, the app failed to import because of an unrelated in-progress edit (`ProjectRef` in `services/documents.py`, another agent's work).
- Health markers and rate limits are in-memory per process: they reset on restart and are not shared across instances (fine for the single Render instance).
- No streaming; `continue` returns at most 800 tokens.
- `HTTP-Referer` is a fixed placeholder (`https://ajaia-docs.local`); it could become a setting once a deploy URL exists.

## Review follow-up
- **Delimiter escaping.** `prompts.py` now uses a regex that turns any `<` starting a `document`-like tag into `&lt;`. It ignores case and whitespace and covers both open and close forms, e.g. `</DOCUMENT>`, `</document >`, `< / Document>`, `<document foo>`. New parametrised test: `test_delimiter_lookalikes_are_neutralised`.
- **Daily cap.** New `AI_DAILY_LIMIT` (default 300): one cap per server process per UTC day, checked after the per-user limit. When it is hit: 429 `AI_RATE_LIMITED` with a "daily limit" message and `details: {scope: "daily", retry_after_seconds}` (seconds until UTC midnight). Only requests that pass both limits are counted. It is in `.env.example`. New test: `test_global_daily_limit`, which patches the setting.
- **Dev DB cleanup.** Deleted the live-test user `live.b2@example.com` (id 4) from the `ajaia` dev DB.
- No live AI calls were made for this follow-up.
