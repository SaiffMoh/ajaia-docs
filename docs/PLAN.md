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
| P0 | Import `.txt`, `.md`, `.docx` (≤ 5 MB) → new editable document |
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
