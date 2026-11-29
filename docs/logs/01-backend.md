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

## Phase 2 (B1): presence + version history (P2-A, P2-B)

### Endpoints
| Method | Path | Access | Notes |
|---|---|---|---|
| POST | `/api/documents/{id}/presence` `{state}` | read | Upserts own row (`INSERT … ON CONFLICT DO UPDATE`, `last_seen = now()`). Returns `{others, version, updated_at, updated_by}`; `others` = rows with `last_seen > now() - interval '20 seconds'`, excluding the caller |
| DELETE | `/api/documents/{id}/presence` | read | 204, removes own row |
| GET | `/api/documents/{id}/versions` | read | `[{id, version, title, created_at, created_by}]`, newest first (`created_at desc, id desc`) |
| GET | `/api/documents/{id}/versions/{vid}` | read | Adds `content_html`. Unknown or foreign vid gives 404 `VERSION_NOT_FOUND` |
| POST | `/api/documents/{id}/versions/{vid}/restore` `{version}` | write | Same compare-and-set as PATCH (409 with `details.current`). Returns `Document` |

### Files
- **New:** `models/document_presence.py`, `models/document_version.py`, `schemas/presence.py`, `schemas/version.py`, `crud/document_presence.py`, `crud/document_version.py`, `services/presence.py`, `services/versions.py`, `routers/presence.py`, `routers/versions.py`, `alembic/versions/0002_presence_versions.py`, `tests/test_presence.py`, `tests/test_versions.py`.
- **Edited:** `models/document.py` (`updated_by_id` + `updated_by`; `owner` now names `foreign_keys`), `models/__init__.py`, `services/documents.py`, `services/seed.py` (seeded docs get `updated_by_id` and a snapshot).
- **Additive only:** `app/main.py` (2 imports, 2 `include_router` calls) and `core/errors.py` (`VersionNotFound` appended).

### Decisions
- **Migration `0002_presence_versions`:** adds `documents.updated_by_id` (FK `ON DELETE SET NULL`), `document_presence` (PK `(document_id, user_id)`, enum `presence_state`) and `document_versions` (index `(document_id, created_at DESC)`). Existing documents get one baseline snapshot, credited to the owner with `created_at = updated_at`.
- **Shared save path:** PATCH and restore both go through `services/documents._save`. It runs the atomic `UPDATE … WHERE version = :v` and sets `updated_by_id`. On success it refreshes the row and calls `versions.record_snapshot` in the same transaction, then commits once.
- **Snapshot rule:** if the latest snapshot is by the same user and `created_at > now() - interval '2 minutes'` (DB clock), it is updated in place; otherwise a new one is inserted. Anything past the newest 50 is pruned. An in-place update keeps the original `created_at`, so a long editing session still produces a new snapshot every ~2 minutes instead of one snapshot forever.
- **Restore always inserts a new snapshot** (no coalescing), so the state it replaced stays restorable and the restore can be undone.
- **Create and import** set `updated_by_id` and record the first snapshot. A PATCH that changes nothing does not snapshot and does not bump the version.
- **Presence and coalescing use only the DB clock** (`now()`), never Python time.

### Verification
- `uv run pytest -q` gives **63 passed in 38.21s**. That total includes B2's `test_ai.py`; mine are 7 presence and 10 version tests. The suite builds the schema with `alembic upgrade head`, so 0002 runs on every test run.
- Tests cover: others exclude self; expiry after 20 s (`last_seen` moved back in the DB, no sleep); stranger presence 404 on POST and DELETE; viewer can heartbeat; presence reports the latest version and editor; same-user saves coalesce; a different user, or a snapshot older than 2 minutes, inserts; newest first; viewer can list but restore is 403; stale restore 409; restore bumps the version and inserts; foreign or unknown vid 404 on GET and restore; cap at 50 (55 alternating saves).
- `DATABASE_URL=…/ajaia uv run alembic upgrade head` applied `0001_initial -> 0002_presence_versions` to the dev DB.
- Live check on `uvicorn --port 8201`, results as expected:
  - Bob heartbeat, then Alice heartbeat: Alice sees Bob as "editing".
  - Bad state: 422 `VALIDATION_ERROR`.
  - Carol heartbeat on doc 1: 404.
  - Versions list: baseline snapshot present.
  - Carol restore on Q3: 403.
  - Restore with stale version: 409.
  - Restore with current version: 200.
  - Foreign vid: 404 `VERSION_NOT_FOUND`.
  - Leave: 204.
  - Server stopped afterwards.

### Gaps
- Presence rows are never garbage-collected (they only go stale); this is fine at this scale.
- `Document` responses do not include `updated_by`; the presence response carries it.
- A baseline snapshot from the migration is credited to the owner even if someone else made the last edit.

## Phase 3 (B1): shared projects (P3-A)

### Endpoints
| Method | Path | Who | Returns |
|---|---|---|---|
| GET | `/api/projects` | any | `[{id, name, owner, my_role, document_count, updated_at}]` (owned or member), `updated_at desc` |
| POST | `/api/projects` `{name}` | any | Project 201 (name trimmed, 1–120 chars) |
| GET | `/api/projects/{id}` | member | `{id, name, owner, my_role, members: [{user, role}], documents: DocSummary[]}` |
| PATCH | `/api/projects/{id}` `{name}` | owner | Project |
| DELETE | `/api/projects/{id}` | owner | 204; docs stay, `project_id` set to NULL by the FK |
| POST | `/api/projects/{id}/members` `{email, role}` | owner | `{user, role}` 201 (`ON CONFLICT` upsert; self gives 422 `CANNOT_SHARE_WITH_SELF`, unknown gives 404 `USER_NOT_FOUND`) |
| DELETE | `/api/projects/{id}/members/{user_id}` | owner | 204; not a member gives 404 `MEMBER_NOT_FOUND` |
| PUT | `/api/documents/{id}/project` `{project_id: int\|null}` | doc owner, and owner or editor of the target project | `Document` |
| POST | `/api/documents` `{title?, project_id?}` / `POST /api/documents/import` (form field `project_id`) | target project owner or editor | creator owns the doc |

- Non-member gets 404 `PROJECT_NOT_FOUND`; project viewer adding docs or non-owner managing the project gets 403.
- `DocSummary` and `Document` now include `access_via: "owner"|"share"|"project"` and `project: {id, name} | null`.

### Decisions
- **`services/access.py` is still the only place roles are decided.**
  - `effective_grant(is_owner, share_role, project_role)` is a pure function: owner wins outright; otherwise the highest of the direct share and the project role. A project owner counts as `editor` on the project's docs. On a tie the direct share wins, so `access_via` is `share`.
  - `require_read/write/owner` now return a `Grant(role, via)`.
  - New: `require_project_read/write/owner` and `project_role_of`.
  - Only the document owner deletes the doc, manages its direct shares or moves it; the project owner does not get document-owner powers.
- **`GET /documents` makes no per-row queries.**
  - `crud.document.list_reachable_not_owned` is one query: documents LEFT JOIN my share, LEFT JOIN projects, LEFT JOIN my membership, filtered to rows with any grant. Owner, updated_by and project (with its owner) are eager-loaded with joined loads.
  - Effective roles are computed in Python by `access.effective_grant`.
  - The project detail view uses one query for its docs as well.
  - A test checks that the statement count for `GET /documents` stays the same after adding 5 project docs.
- **Migration `0003_projects`** (down_revision `0002_presence_versions`):
  - Adds `projects` (index on `owner_id`) and `project_members`. Members reuse the existing `share_role` enum (`create_type=False`), with unique `(project_id, user_id)` and an index on `user_id`.
  - Adds `documents.project_id` (FK ON DELETE SET NULL, indexed).
- **Moving a doc** changes neither `version` nor `updated_at`, so it never causes a content 409 for someone editing.
- **Import checks project permission before reading the file**, and `create_document` checks again.
- **Project `updated_at`** is bumped on rename and on member changes.
- **Seed:** Alice owns "Product launch", with Bob as editor and Carol as viewer. It contains "Launch checklist" (owned by Alice, with a snapshot). Seeding is idempotent.

### Tests
- Two existing assertions changed because Bob and Carol now also reach "Launch checklist" through the project: `test_shared_doc_appears_in_recipient_shared_not_owned` and `test_revoke_removes_access`.
- New `tests/test_projects.py` (16 tests):
  - viewer member reads (200) but can't write (403);
  - editor member writes but can't delete or share;
  - removed member gets 404 (doc and project);
  - highest role wins (direct viewer + project editor gives `editor` via `project`; demoted, it falls back to the share);
  - project owner is editor on a member's doc;
  - project delete keeps docs;
  - non-member gets 404 on the project, its docs and PATCH;
  - move requires doc owner plus editor membership (403/403/404, then in and out);
  - viewer member can't create or import into the project (403);
  - editor member can import into the project;
  - member rules (self 422, unknown 404, non-owner 403, upsert, missing 404);
  - rename is owner-only, trims, blank gives 422;
  - a direct-share doc keeps `access_via: share`;
  - the query-count test above.
- `uv run pytest -q` gives **124 passed in 78.26s** (full suite on `ajaia_test`, including the other agents' tests).
- Live check on `:8201` after `alembic upgrade head` on the dev DB (0002 → 0003). Results:
  - Carol's `/projects` shows "Product launch" as viewer.
  - Her shared list shows "Launch checklist" as viewer via `project`.
  - Carol PATCH on the project doc: 403.
  - Carol create in the project: 403.
  - Empty project name: 422.
  - Bob on Alice's private project: 404 `PROJECT_NOT_FOUND`.
  - Cleanup delete: 204.
  - Server stopped afterwards.

### Gaps
- Projects are flat: no nesting, no project-level shares by link.
- A project's `updated_at` does not follow document edits.
