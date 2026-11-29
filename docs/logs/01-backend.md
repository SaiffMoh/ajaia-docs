# 01 – Backend

## Built
- `backend/` FastAPI app (uv, Python 3.12) implementing the full PLAN API contract under `/api` (Swagger `/api/docs`, OpenAPI `/api/openapi.json`).
- Layers: `routers/` (thin) → `services/` (transactions, access, raise `AppError`) → `crud/` (queries) → `models/`. One entity per file.
- `core/config.py` (env settings + limits + DB URL normalisation), `core/security.py` (bcrypt, HS256 JWT), `core/errors.py` (AppError hierarchy), `core/sanitize.py` (nh3 allowlist).
- `services/access.py` is the only place roles are resolved: no relationship → 404 `DOCUMENT_NOT_FOUND`, viewer write / non-owner manage → 403 `FORBIDDEN`.
- Alembic (async env, asyncpg) with one migration `0001_initial`: users (unique + lowercase check on email), documents (indexes on owner_id, updated_at), document_shares (unique(document_id,user_id), index on user_id, enum `share_role`), all FKs `ON DELETE CASCADE`.
- Idempotent seed at startup (`SEED_DEMO=true`): alice/bob/carol, two docs and shares per PLAN.
- `docker-compose.yml` (db on 5462 with `ajaia_test` created via `backend/docker/initdb`, plus `app` building root `Dockerfile`), `backend/docker-entrypoint.sh` (migrate with retry, then uvicorn on `${PORT:-8200}`), `backend/.env.example`.
- 35 pytest tests against real Postgres (`ajaia_test`).

## Decisions
- **Concurrency:** `UPDATE documents SET ..., version = version + 1, updated_at = now() WHERE id = :id AND version = :v`; rowcount 0 → 409 `VERSION_CONFLICT`, `details.current` = full Document JSON (with caller's `my_role`).
- **Sanitization** runs on every save, create and import (nh3 strips `<script>`/`<style>` content, event handlers, `style`, `javascript:` URLs; links get `rel="noopener noreferrer"`).
- **Title** is trimmed; empty → "Untitled document". Title > 200 → 422; content > 1 MB (UTF-8 bytes) → 413 `CONTENT_TOO_LARGE`.
- **Import:** extension check first (415), then chunked read with 5 MB cap (413), whitespace-only → 422 `EMPTY_FILE`, unreadable .docx / no content → 422 `IMPORT_FAILED`. Title = filename stem.
- **Shares:** upsert by lowercased email; POST always returns 201 (create or role update). Revoking a non-existent share → 404 `SHARE_NOT_FOUND`.
- **Errors:** `AppError`, `RequestValidationError` (→ `VALIDATION_ERROR`, `details.errors[]`), Starlette HTTP errors and unhandled exceptions (→ 500 `INTERNAL_ERROR`) all render the envelope.
- **DB URL:** `postgres://`/`postgresql://` → `postgresql+asyncpg://`; `sslmode`/`channel_binding` stripped, `ssl=True` passed via connect_args when sslmode was require/verify-*.
- **SPA:** if `STATIC_DIR` exists, `/assets` is mounted and a catch-all GET serves real files or `index.html`; `/api/*` unknown paths still return a JSON 404.
- Alembic uses the async engine (no psycopg needed). `python-docx` is a dev dependency, only used to build a .docx fixture in tests.
- Seed caches the bcrypt hash per process (tests went from 115s to 31s).

## Verification
```
docker compose up -d db                       # started, ajaia_test present
cd backend && uv sync                         # ok
DATABASE_URL=postgresql://ajaia:ajaia@localhost:5462/ajaia uv run alembic upgrade head   # ran 0001_initial
uv run pytest -q                              # 35 passed in 30.87s
uv run uvicorn app.main:app --port 8200       # live curl checks:
```
| Check | Result |
|---|---|
| login alice, GET /documents | 200, owned = Q3 + Welcome, shared = [] |
| PATCH with current version | 200 |
| PATCH with stale version | 409 `VERSION_CONFLICT`, details.current present |
| carol PATCH Q3 (viewer) | 403 `FORBIDDEN` |
| carol GET Welcome (no access) | 404 `DOCUMENT_NOT_FOUND` |
| POST /documents `{"bogus":1}` | 422 `VALIDATION_ERROR` |
| import hello.md | 201, `<h1>Hello</h1><ul><li>a</li>…` |
| import x.exe | 415 `UNSUPPORTED_FILE_TYPE` |
| no token | 401 `UNAUTHORIZED` |
| STATIC_DIR set: `/documents/5`, `/assets/a.js`, `/api/nope` | index.html, asset, JSON 404 |

Server stopped afterwards; test import was deleted from the dev DB.

## Gaps
- No rate limiting on login; JWT stored client-side (no refresh tokens).
- Root `Dockerfile` is owned by the main session; compose `app` service assumes it runs `backend/docker-entrypoint.sh` and sets `STATIC_DIR`.
- Version history (P1) not implemented.

## Review fixes (post-audit)
1. **Import/create content cap:** `services/documents.clean_content` sanitizes and then enforces `MAX_CONTENT_BYTES` on the stored HTML. It runs for create, import and PATCH and returns 413 `CONTENT_TOO_LARGE`. It also rejects input over 4 MB before sanitizing. Test: 1 MB of `<` in a .txt returns 413.
2. **Login timing:** unknown emails are still checked with bcrypt against a fixed dummy hash (`core/security.DUMMY_PASSWORD_HASH`).
3. **`APP_ENV`** (default `dev`): with `APP_ENV=prod`, `Settings` validation fails at import if `JWT_SECRET` is the dev default or shorter than 32 bytes, so the app won't start.
4. **Upload size before parsing:** `ImportSizeLimitMiddleware` (pure ASGI, only on `POST /api/documents/import`) returns 413 `FILE_TOO_LARGE` when Content-Length is over 5 MB + 64 KB. It has to be middleware because FastAPI parses form bodies before dependencies run. Chunked uploads are still capped by the importer's chunked read.
5. **Zip bomb:** before mammoth runs, the .docx zip entry sizes are added up; over 50 MB (or not a zip) returns 422 `IMPORT_FAILED`. Conversion (mammoth/markdown) and bcrypt hash/verify run in `run_in_threadpool`.
6. **Sanitizer:** nh3 0.3.8 has no `generic_attributes` parameter, so default generic attributes are turned off with `attributes={"a": {"href"}, "*": set()}`. Tests cover `data:` URLs, `<iframe>`, `<style>` and `title`/`lang`.
8. **No-op PATCH** (only `version` sent) returns the current document without bumping the version, or 409 if the version is stale.
9. **Share upsert** is now `INSERT ... ON CONFLICT ON CONSTRAINT uq_document_shares_document_user DO UPDATE SET role`.
10. **JWT decode** requires the `exp` and `sub` claims.
11. **New tests:** viewer GET returns 200; editor POST/DELETE on shares returns 403; stranger DELETE returns 404; tokens without `exp` are rejected; unknown-email login; prod secret guard. **conftest now builds the schema with `alembic upgrade head`** in a subprocess (it drops and recreates `public` first), so every test run exercises the migration.
- Skipped item 7 (revoke-vs-write race), which is logged as tech debt by the main session.
- `uv run pytest -q` gives **46 passed in 30.77s**.
