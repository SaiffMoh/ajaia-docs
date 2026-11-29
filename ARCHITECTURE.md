# Architecture note

## The product slice I chose

The brief asks for a Google-Docs-inspired editor in a few hours. I treated it as an internal tool a team would trust on day one. The depth goes into three things a real collaborative editor can't get wrong:

1. **Access is enforced, not just hidden.** Sharing is only useful if it is trustworthy.
2. **Content is safe.** Imported Word files, pasted HTML and AI output are all untrusted input.
3. **Work is never silently lost.** Autosave plus several people is the classic way to destroy someone's changes.

Every feature added after the core had to *deepen* one of those three, not just add surface:
- **Projects** deepen sharing: role inheritance, still enforced in one place.
- **Presence, live updates and version history** deepen "never lose work".
- **AI assist** reuses the same access check and the same sanitizer.

## System

```
Browser ── React SPA (Vite, Tiptap) ──┐
                                      │  same origin: /api/*  (JWT bearer)
                     ┌────────────────▼──────────────────┐
                     │ FastAPI (one Docker image)         │──▶ PostgreSQL
                     │ routers → services → crud → models │    (Neon in prod, postgres:16 locally)
                     │ access.py · sanitize.py            │
                     │ also serves the built SPA          │──▶ OpenRouter → Groq (optional AI)
                     └────────────────────────────────────┘
```

| Layer | Choice | Why |
|---|---|---|
| Editor | Tiptap v3 (ProseMirror) | Real document model, schema-constrained output, extensions for every format |
| Frontend | React 19, Vite, TypeScript strict, Tailwind v4 | Fast to build; one typed API client mirrors the backend contract |
| Backend | FastAPI, SQLAlchemy 2 async, Alembic, Pydantic v2 | Strict layering, migrations in git |
| Storage | PostgreSQL | Relational sharing data, atomic conditional updates, unique constraints, DB clock |
| AI | OpenAI-compatible HTTP to OpenRouter (free router) and Groq | Free tiers, provider fallback, no vendor SDK lock-in |
| Deploy | One image on Back4app (free container) + a Vercel serverless variant; Neon free Postgres | Reviewers pay nothing; same image locally and in prod; hosts are swappable (ADR-0001) |

## Key decisions

**1. One place decides access, including inheritance.**
`services/access.py` returns a user's effective role on a document and *why*. The role is the highest of three grants:
- **owner**
- **direct share** (viewer or editor)
- **project membership**: the project owner counts as editor

Every endpoint calls it: documents, shares, versions, presence, AI, move.

| Situation | Result |
|---|---|
| No relationship to the document | **404**, never 403, so document IDs can't be probed |
| Too low a role | **403** |
| Delete, manage direct shares, move into a project | Document owner only |
| Detach a document from a project | Document owner or project owner |

The UI shows the reason on every row ("Editor · via project Launch"), and tests cover each combination.

**2. Store sanitized HTML, not editor JSON.**
HTML is what Tiptap reads and writes, what imports produce (`markdown`, `mammoth`), what the AI's Markdown becomes, and what export needs. One nh3 (Rust `ammonia`) allowlist mirrors exactly what the editor can produce. It runs on save, import, restore, version preview and AI output.
- Inline `style` is limited to `text-align`, `font-family` and `font-size`, and each value is checked against a fixed list. That rules out overlays, `url()` loads and giant text.
- Every `<input>` is forced to a disabled checkbox.
- Scripts, iframes, event handlers and `javascript:`/`data:` URLs are removed.

**3. Never lose work: four layers, cheapest first.**

| Layer | Mechanism |
|---|---|
| Conflict detection | Each save sends its base `version`; one atomic `UPDATE … WHERE version = :v`. Stale → **409** with the current doc; UI offers Load latest / Keep mine |
| Awareness | Presence heartbeat every 5 s (DB clock, 20 s window): avatars and "editing" state |
| Live updates | The heartbeat also returns the latest version. A newer version with no local edits shows "Bob updated this document · Load changes" |
| History | Snapshot per save, coalesced per user per 2 minutes, capped at 50; restore uses the same compare-and-set and always creates a new snapshot, so a restore can be undone |

Real-time co-editing (CRDTs) is the long-term answer, but these four layers make concurrent use safe today at a fraction of the cost.

**4. AI assist degrades instead of breaking.**
- **Provider order:** OpenRouter (`openrouter/free`) first, then Groq (`openai/gpt-oss-20b`). The service falls through on timeout, 401/402/403 (bad key or no credits), 404, 429 and 5xx.
- **Remembering bad keys:** a provider that returns 401/402/403 is skipped for 5 minutes.
- **When everything fails:** the API returns `503 AI_UNAVAILABLE` with a user-safe reason, and the UI says AI isn't available. The editor is never blocked.
- **Prompt safety:** the document is passed as data between case-insensitive delimiters.
- **Cost limits:** input capped at 12k characters, output at 800 tokens, plus per-user and daily caps.
- **Output:** sanitized like any other HTML.
- **No keys set:** the feature reports "not configured" and hides itself.

**5. Import converts files into documents.**
`.txt`, `.md` and `.docx` (up to 4 MB) become editable documents. I chose this over stored attachments because it is more useful in an editor and free hosting has no persistent disk. Hardening found in review:
- Content-Length is checked before the body is parsed.
- `.docx` uncompressed size is capped (zip bombs).
- Conversion runs off the event loop.
- The result must fit the same 1 MB content limit as an edit.

**6. Invite-gated signup.**
Seeded accounts make sharing testable in seconds. Signup exists but needs an invite code: it's an internal tool, and an open form on a URL that carries AI keys would let anyone burn the quota. Login and signup are rate-limited per IP.

**7. Same image everywhere.**
- A multi-stage Dockerfile builds the SPA and FastAPI serves it: one origin, no CORS, one service.
- The container migrates the database and seeds idempotently on start.
- Secrets come only from env. `APP_ENV=prod` refuses to start with a weak `JWT_SECRET`.

## Data model

```
users              id, email (unique, lowercase check), name, password_hash
documents          id, owner_id, project_id?, title ≤200, content_html ≤1 MB, version, updated_by_id, timestamps
document_shares    document_id, user_id, role viewer|editor            unique(document_id, user_id)
projects           id, owner_id, name ≤120, timestamps
project_members    project_id, user_id, role viewer|editor            unique(project_id, user_id)
document_versions  id, document_id, version, title, content_html, created_by_id, created_at   (≤50 per doc)
document_presence  document_id, user_id, state viewing|editing, last_seen (DB clock)        PK(document_id, user_id)
```
Three Alembic migrations, linear history. Every foreign key has an explicit `ondelete`.

## What I cut and why

| Cut | Why | What I'd do next |
|---|---|---|
| Real-time co-editing, live cursors | CRDT + websockets is days of work; the four layers above already make concurrent use safe | Yjs + Hocuspocus |
| Comments / suggestion mode | Needs anchors that survive edits | Tiptap comment marks + comments table |
| File attachments | No persistent disk on the free host; import covers the need | S3/R2 + attachments table |
| Email verification, password reset | Invite-gated internal tool | SSO (OIDC) or magic links |
| Nested folders, project link sharing | Flat projects prove the inheritance model | Folder tree, share-by-link with expiry |

Smaller shortcuts are tracked in [docs/tech-debt.md](docs/tech-debt.md).

## Quality

- **159 backend tests** on real Postgres; the schema is built by the actual Alembic migrations.
- **8 Playwright journeys** against the real stack, including two browsers at once.
- **CI** on every push: backend tests, frontend build, Docker build.
- **Two independent Opus reviews** found 8 real issues in code that already passed its own tests. All fixed or logged ([docs/logs/](docs/logs/)).
