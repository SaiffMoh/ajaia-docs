# 07 – Invite-code signup backend (Phase 3b)

Agent: B2 (Opus). Not committed.

## Built
- `GET /api/auth/config` (public) returns `{"signup_enabled": bool}`. It is true only when `INVITE_CODE` is set and not blank.
- `POST /api/auth/register` (public) takes `{name, email, password, invite_code}` and returns 201 with the same body as login: `{access_token, token_type, user}`.
  - The request is rate-limited first. Then checks run in this order: signup disabled → 403 `SIGNUP_DISABLED`; wrong code (`hmac.compare_digest`) → 403 `INVALID_INVITE_CODE`; weak password → 422 `WEAK_PASSWORD`; email already used → 409 `EMAIL_TAKEN`.
  - A strong password has at least 10 characters, a letter and a digit, and is at most 72 bytes (bcrypt 5 raises above that).
  - The service commits. If two registrations race on the same email, the `IntegrityError` also becomes `EMAIL_TAKEN`.
  - Schema: `extra="forbid"`. Name has whitespace collapsed and must be 1–80 characters. Email is stripped, lowercased and checked with a simple regex (email-validator rejects the seeded `.test` TLD). Invite code is stripped. The password is never altered. Bad shape → 422 `VALIDATION_ERROR`.
  - bcrypt runs in the thread pool (`run_in_threadpool`), same as login.
- Rate limits: `core/ratelimit.py`, an in-memory sliding window per process. Register allows 5 per IP per 10 minutes; every attempt counts, including wrong codes, so the code cannot be brute-forced. Login allows 10 per IP per minute. Over the limit → 429 `RATE_LIMITED` with `details.retry_after_seconds`. The client IP is the first `X-Forwarded-For` hop, else the socket peer.

## Files
- Owned: `app/services/auth.py`, `app/routers/auth.py`, `app/schemas/auth.py`, `app/core/ratelimit.py`, `tests/test_signup.py`.
- Additive edits:
  - `core/config.py`: `invite_code`, `login_rate_limit_per_minute`, `register_rate_limit_per_10_minutes`.
  - `core/errors.py`: `SignupDisabled`, `InvalidInviteCode`, `WeakPassword`, `EmailTaken`, `RateLimited`.
  - `.env.example`: a commented signup block.
  - `tests/conftest.py`: 2 env lines that raise the login/register limits for the suite, because every fixture logs in from the same test IP. This file is outside my ownership; flagged to main.

## Verification
- `tests/test_signup.py`: 18 passed. Covers disabled (unset/empty/blank), public config, wrong codes, 4 weak-password cases, case-insensitive duplicates (including a seeded account), success → `/me`, login and `/users` visibility for Alice, 422 validation, register and login 429 per IP, and a different X-Forwarded-For counting as a different client.
- Full suite on `ajaia_test_ai`: **142 passed**.
- Live HTTP on :8211 against the dev DB (server stopped afterwards):

  | Request | Result |
  |---|---|
  | `GET /auth/config` | `signup_enabled: true` |
  | Bad invite code | 403 `INVALID_INVITE_CODE` |
  | Weak password | 422 `WEAK_PASSWORD` |
  | Bad shape | 422 `VALIDATION_ERROR` |
  | Valid registration | 201 |
  | Same email, different case | 409 `EMAIL_TAKEN` |
  | Login as the new user | works |
  | 6th register attempt from the same IP | 429 with `retry_after_seconds` ≈ 597 |

  This created the user `live.b2@example.com` (id 4) in the **dev** DB.
- The AI endpoints were also checked live, with no provider calls: status `available: true` with both providers; assist on a stranger's document → 404; bad action → 422.

## Gaps
- Limits are per process and reset on restart.
- `X-Forwarded-For` is trusted, so a client that reaches the app directly (not through Render's proxy) can spoof its IP and get around the limit.
- `EMAIL_TAKEN` reveals that an account exists, but only to holders of the invite code (accepted in the plan).
- No email verification and no password reset.
