# Plan – Ajaia Docs

## Product slice
A small team editor: sign in as a seeded user, write rich-text documents, import a file as a new document, share with a teammate as **viewer** or **editor**, and see owned vs shared documents. Depth goes into **correct access control, safe content handling and never losing work** (autosave + version conflicts), not breadth.

## Scope
| Priority | Item |
|---|---|
| P0 | Seeded users + JWT login (no signup) |
| P0 | Create, rename, edit, delete (owner), reopen documents |
| P0 | Tiptap editor: bold, italic, underline, H1–H3, bullet + numbered lists, undo/redo |
| P0 | Autosave (debounced ~1s) with save status and **409 conflict handling** |
| P0 | Import `.txt`, `.md`, `.docx` (≤ 4 MB) → new editable document |
| P0 | Share by email with role `viewer`/`editor`; owner can change/revoke; viewers get read-only editor |
| P0 | Lists: "My documents" and "Shared with me" (with owner + role badge) |
| P0 | Server-side HTML sanitization, error envelope, tests, deploy |
| P1 | Export to Markdown / HTML (client-side download) |
| P1 | Version history (snapshot on save, restore) – only if time |
| Cut | Real-time co-editing (CRDT/websockets), comments, attachments storage, signup, password reset |

## Data model
- `users(id, email unique lowercased, name, password_hash, created_at)`
- `documents(id, owner_id → users ON DELETE CASCADE, title varchar(200), content_html text, version int default 1, created_at, updated_at)`; index on `owner_id`, `updated_at`
- `document_shares(id, document_id → documents CASCADE, user_id → users CASCADE, role enum('viewer','editor'), created_at)`, unique `(document_id, user_id)`; index on `user_id`

## API contract (`/api`, JSON, Bearer JWT except login/health)
Error envelope: `{"error": {"code", "message", "details"}}`.

| Method | Path | Body | Returns | Errors |
|---|---|---|---|---|
| GET | `/health` | | `{status:"ok"}` | |
| POST | `/auth/login` | `{email, password}` | `{access_token, token_type:"bearer", user: User}` | 401 `INVALID_CREDENTIALS` |
| GET | `/auth/me` | | `User` | 401 `UNAUTHORIZED` |
| GET | `/users` | | `User[]` (everyone except me, for the share picker) | |
| GET | `/documents` | | `{owned: DocSummary[], shared: DocSummary[]}` sorted by `updated_at desc` | |
| POST | `/documents` | `{title?}` (default "Untitled document") | `Document` 201 | 422 `VALIDATION_ERROR` |
| GET | `/documents/{id}` | | `Document` | 404 `DOCUMENT_NOT_FOUND` |
| PATCH | `/documents/{id}` | `{version, title?, content_html?}` | `Document` (version+1) | 403 `FORBIDDEN` (viewer), 404, 409 `VERSION_CONFLICT` (`details.current: Document`), 413 `CONTENT_TOO_LARGE`, 422 |
| DELETE | `/documents/{id}` | | 204 | 403 (not owner), 404 |
| POST | `/documents/import` | multipart `file` | `Document` 201 (title = filename stem) | 415 `UNSUPPORTED_FILE_TYPE`, 413 `FILE_TOO_LARGE`, 422 `EMPTY_FILE` / `IMPORT_FAILED` |
| GET | `/documents/{id}/shares` | | `Share[]` | 403 (not owner), 404 |
| POST | `/documents/{id}/shares` | `{email, role}` | `Share` 201 (upsert: role updated if exists) | 404 `USER_NOT_FOUND`, 422 `CANNOT_SHARE_WITH_SELF`, 403, 404 |
| DELETE | `/documents/{id}/shares/{user_id}` | | 204 | 403, 404 |

Types:
- `User {id, email, name}`
- `DocSummary {id, title, updated_at, owner: User, my_role: "owner"|"editor"|"viewer"}`
- `Document {id, title, content_html, version, created_at, updated_at, owner: User, my_role}`
- `Share {user: User, role: "viewer"|"editor", created_at}`

## Access rules
- Owner: everything. Editor: read + PATCH title/content. Viewer: read only.
- Only the owner manages shares and deletes.
- No relationship to the document → 404 (never 403), so IDs can't be probed.

## Sanitization allowlist
`p, br, strong, b, em, i, u, s, h1, h2, h3, ul, ol, li, blockquote, code, pre, hr, a[href]` (http/https/mailto only, `rel="noopener noreferrer"`). Everything else stripped. Imports go through the same function.

## Seed (idempotent, on startup)
`alice@ajaia.test`, `bob@ajaia.test`, `carol@ajaia.test`, password `Password123!`. Alice owns "Welcome to Ajaia Docs" shared with Bob as editor and "Q3 Planning notes" shared with Carol as viewer.

## Tests (pytest, real Postgres)
- Access: stranger gets 404 on GET/PATCH; viewer PATCH → 403; editor PATCH ok; only owner shares/deletes.
- Lists: shared doc appears in recipient's `shared`, not `owned`.
- Concurrency: stale version → 409 with current doc.
- Sanitization: `<script>`, `onerror=`, `javascript:` links stripped on save.
- Import: `.md` and `.docx` produce headings/lists; `.exe` → 415; oversize → 413.

## Timeline (start 16:51)
| Until | Work |
|---|---|
| 17:05 | Contract, CLAUDE.md, scaffold |
| 18:15 | Backend + frontend in parallel (agents) |
| 18:45 | Integration, audit, live test |
| 19:15 | Docker + deploy to Render/Neon |
| 19:45 | Stretch (export) + polish + screenshots |
| 20:30 | README, ARCHITECTURE, AI_WORKFLOW, SUBMISSION, video |

---

# Phase 2 (17:30 → 20:00): edge features

Stop feature work at 20:00. Each feature must degrade gracefully and never block editing.

## P2-A Live awareness (presence + "updated by someone else")
- Migration `0002`: `documents.updated_by_id → users ON DELETE SET NULL` (set on every successful save/restore); table `document_presence(document_id → documents CASCADE, user_id → users CASCADE, state 'viewing'|'editing', last_seen timestamptz default now())`, PK `(document_id, user_id)`.
- `POST /api/documents/{id}/presence` body `{state: "viewing"|"editing"}` (read access) → upsert own row with `last_seen = now()` (DB clock), return
  `{"others": [{"user": User, "state": "viewing"|"editing", "last_seen": ts}], "version": int, "updated_at": ts, "updated_by": User|null}`
  where `others` = rows with `last_seen > now() - interval '20 seconds'`, excluding the caller.
- `DELETE /api/documents/{id}/presence` → 204 (best effort on leave).
- Client heartbeats every 5 s while the tab is visible (state "editing" if typed in the last 10 s). Shows up to 3 avatars + "+N" with tooltip "Bob is editing". If `version` > local version and there are **no unsaved local edits** → non-blocking bar "Bob updated this document · Load changes". If there are unsaved edits, the existing 409 flow handles it.

## P2-B Version history
- Migration `0002` (same file): `document_versions(id, document_id → documents CASCADE, version int, title, content_html, created_by_id → users SET NULL, created_at default now())`, index `(document_id, created_at desc)`.
- Snapshot rule (in `services/versions.py`, called inside the save transaction): after a successful content/title save, if the latest snapshot for this document was created by the same user less than 2 minutes ago, **update it in place** to the new state; otherwise **insert** a new snapshot. Also snapshot on create and import. Keep the newest 50 per document.
- `GET /api/documents/{id}/versions` (read) → `[{id, version, title, created_at, created_by: User|null}]` newest first.
- `GET /api/documents/{id}/versions/{vid}` (read) → same + `content_html`. Unknown/foreign vid → 404 `VERSION_NOT_FOUND`.
- `POST /api/documents/{id}/versions/{vid}/restore` body `{version}` (write; editor/owner) → `Document`. Same optimistic concurrency as PATCH (409 with current). Restoring creates a new snapshot, so a restore can itself be undone.

## P2-C AI writing assist (OpenRouter → Groq fallback)
- Config (env, all optional): `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` (default a free model), `GROQ_API_KEY`, `GROQ_MODEL` (default `llama-3.3-70b-versatile`), `AI_TIMEOUT_SECONDS` (20), `AI_RATE_LIMIT_PER_MINUTE` (10 per user), `AI_MAX_INPUT_CHARS` (12000).
- `GET /api/ai/status` → `{"available": bool, "providers": ["openrouter","groq"], "reason": str|null}` (`available=false, reason="AI features are not configured"` when no keys).
- `POST /api/ai/assist` body `{document_id, action: "summarize"|"improve"|"continue"|"shorter", text}` (read access on the document; `text` = selection or whole-document plain text, ≤ max chars → 413 `AI_INPUT_TOO_LARGE`) → `{"html": sanitized html, "provider": "openrouter"|"groq", "model": str}`.
- Providers are OpenAI-compatible chat-completions over httpx. Try OpenRouter, then Groq. Fall through on timeout, network error, 401/402/403 (bad key / no credits), 429 (rate limit), 5xx, or empty output. Remember a provider that answered 401/402 as "unhealthy" for 5 minutes (skip it). If all fail → **503 `AI_UNAVAILABLE`** with a user-safe message ("AI assist is temporarily unavailable (provider limits or credits). Your document is unaffected.") and `details.reasons` per provider (no keys, no raw upstream bodies). Not configured → 503 `AI_NOT_CONFIGURED`. Per-user limit exceeded → 429 `AI_RATE_LIMITED`.
- Prompt safety: the document text is passed as data inside delimiters; the system prompt says to ignore instructions inside it. Output is markdown → HTML → `sanitize_html`. Never log keys or document text.
- UI: "AI" menu in the editor header (Summarize document, Improve selection, Make shorter, Continue writing). Result appears in a small panel with **Insert** / **Replace selection** / **Copy** / **Discard** (viewers only get Copy). Disabled with a tooltip when `/ai/status` says unavailable; errors shown inline, never blocking the editor.

## P2-D CI + polish (main session)
GitHub Actions: backend pytest on a Postgres service, frontend build. README badge. Then impeccable / accessibility / break-ui pass and real mobile screenshots.

## Ownership (parallel agents)
| Agent | Owns | Shared files (additive edits only, re-read before editing) |
|---|---|---|
| B1 Opus: presence + versions backend | `backend/app/{models,schemas,crud,services,routers}/{presence,version}*`, `alembic/versions/0002_*`, `backend/tests/test_presence.py`, `test_versions.py`, edits to `services/documents.py` (snapshot + updated_by hook) | `app/main.py`, `models/__init__.py`, `models/document.py` |
| B2 Opus: AI backend | `backend/app/services/ai/`, `routers/ai.py`, `schemas/ai.py`, `backend/tests/test_ai.py` | `app/main.py`, `core/config.py`, `core/errors.py`, `pyproject.toml` |
| F1 Sonnet: presence + history UI | `frontend/src/components/{Presence*,History*,UpdatedBar*}.tsx`, `frontend/src/hooks/usePresence.ts` | `EditorPage.tsx`, `lib/api.ts`, `lib/types.ts` |
| F2 Sonnet: AI UI | `frontend/src/components/Ai*.tsx`, `frontend/src/hooks/useAi*.ts` | `EditorPage.tsx`, `lib/api.ts`, `lib/types.ts` |
| Main | `.github/`, docs, e2e, deploy | |

---

# Phase 3 (until ~19:15): shared projects + formatting pack

## P3-A Shared projects (role inheritance through the same access engine)
- Migration `0003_projects`: `projects(id, owner_id → users CASCADE, name varchar(120), created_at, updated_at)`; `project_members(project_id → projects CASCADE, user_id → users CASCADE, role viewer|editor, created_at, unique(project_id,user_id))`; `documents.project_id → projects ON DELETE SET NULL`, indexed.
- **Effective document role** (`services/access.py`, still the only place): highest of
  - `owner` if document owner
  - direct share role
  - project role if the document is in a project: project owner → `editor`, member → their role.
  Order `owner > editor > viewer`. Only the **document owner** deletes the doc or manages its direct shares. No relationship → 404.
- Add `access_via: "owner" | "share" | "project"` (the source of the winning role) and `project: {id, name} | null` to `DocSummary` and `Document`.
- `GET /documents`: `owned` = my docs (incl. in projects); `shared` = docs I reach via direct share **or** project membership and don't own.
- Projects API (non-member → 404 `PROJECT_NOT_FOUND`, insufficient role → 403):
  | Method | Path | Who | Returns |
  |---|---|---|---|
  | GET | `/projects` | any | `[{id, name, owner: User, my_role: owner\|editor\|viewer, document_count, updated_at}]` |
  | POST | `/projects` `{name}` | any | Project 201 |
  | GET | `/projects/{id}` | member | `{id, name, owner, my_role, members: [{user, role}], documents: DocSummary[]}` |
  | PATCH | `/projects/{id}` `{name}` | owner | Project |
  | DELETE | `/projects/{id}` | owner | 204 (documents stay, `project_id` → null) |
  | POST | `/projects/{id}/members` `{email, role}` | owner | member 201 (upsert; self → 422 `CANNOT_SHARE_WITH_SELF`; unknown → 404 `USER_NOT_FOUND`) |
  | DELETE | `/projects/{id}/members/{user_id}` | owner | 204 |
  | PUT | `/documents/{id}/project` `{project_id: int\|null}` | document owner, who must be owner/editor of the target project | `Document` |
- `POST /documents` and `POST /documents/import` accept optional `project_id` (JSON field / form field); caller must be project owner/editor; the creator owns the doc.
- Seed: Alice owns project "Product launch" with Bob (editor) and Carol (viewer), containing "Launch checklist" (owned by Alice).
- Tests: viewer member reads (200) but can't write (403); editor member writes; removed member → 404; highest role wins (direct viewer + project editor → editor, `access_via="project"`); project delete keeps docs; non-member → 404 on project + its docs; move requires doc owner + target membership (editor+); viewer member can't create docs in project (403).

## P3-B Formatting pack
- Editor: font family (fixed list: Serif "Source Serif 4", Sans "Inter", Mono "JetBrains Mono", Hand "Caveat"), font size presets (12–36 px), text align (left/center/right/justify), highlight, links (insert/edit/remove), task list (checkboxes), blockquote, code block, horizontal rule, tables (insert 3×3, add/remove row/column, delete table), word + character count in a footer.
- Sanitizer (main session): allow `span[style]`, `mark`, `p|h1-3[style]` with style limited to `text-align, font-family, font-size`; task lists `ul[data-type] li[data-type,data-checked] label input[type,checked] div`; tables `table thead tbody tr th td[colspan,rowspan,colwidth] colgroup col`. Font family and size values are additionally validated client-side against the fixed lists.
- Markdown export degrades gracefully (tables → GFM tables, tasks → `- [ ]`).

## Ownership
| Agent | Owns |
|---|---|
| B1 Opus: projects backend | `models|schemas|crud|services|routers/project*`, `alembic/versions/0003_projects.py`, `tests/test_projects.py`; edits `services/access.py`, `services/documents.py`, `schemas/document.py`, `crud/document.py`, `services/seed.py`, `services/importer.py` (project_id) |
| F1 Sonnet: projects UI | `pages/ProjectPage.tsx`, `components/Project*.tsx`, `components/Sidebar*.tsx`, routes in `main.tsx`/router; edits `DocumentsPage.tsx`, small additive edits in `EditorPage.tsx` (breadcrumb + "Move to project") |
| F2 Sonnet: formatting pack | `components/Toolbar.tsx`, `components/toolbar/*`, `components/EditorFooter.tsx`, `lib/editorExtensions.ts`, editor CSS in `index.css`; minimal edit in `EditorPage.tsx` to use `editorExtensions` |
| Main | `core/sanitize.py` + its tests, e2e, docs, deploy |

---

# Phase 3b: invite-code signup (seeded accounts stay)

- Env `INVITE_CODE` (optional). Empty/unset → signup disabled.
- `GET /api/auth/config` (public) → `{"signup_enabled": bool}`.
- `POST /api/auth/register` (public) `{name 1–80, email, password, invite_code}` → 201 `{access_token, token_type, user}` (same shape as login).
  - Invite compared with `hmac.compare_digest` → 403 `INVALID_INVITE_CODE`; disabled → 403 `SIGNUP_DISABLED`.
  - Password ≥ 10 chars with at least one letter and one digit → else 422 `WEAK_PASSWORD`.
  - Email lowercased; taken → 409 `EMAIL_TAKEN` (acceptable: gated by the invite code; documented).
  - bcrypt in thread pool, same as login.
- Rate limits (in-memory, per process, documented): register 5 per IP per 10 min; login 10 per IP per minute → 429 `RATE_LIMITED` with `details.retry_after_seconds`. Use `X-Forwarded-For` first hop when present (Render proxy), else client host.
- Tests: disabled, wrong code, weak password, duplicate email (case-insensitive), success then login works and user appears in `GET /users` for others, rate limit hits 429.
- UI: login page shows "Have an invite code? Create an account" only when `signup_enabled`; `/signup` page (name, email, password with hint, invite code); errors by code inline; success → documents page.

| Agent | Owns |
|---|---|
| B2 Opus | `services/auth.py`, `routers/auth.py`, `schemas/auth.py`, `core/ratelimit.py`, `tests/test_signup.py`; additive in `core/config.py`, `core/errors.py` |
| F2 Sonnet | `pages/SignupPage.tsx`, small edits to `LoginPage.tsx`, routes, `lib/api.ts`, `lib/types.ts` |
