# Architecture note

## The product slice I chose

The brief asks for a Google-Docs-inspired editor in a few hours. I treated it as an internal tool a team would actually use on day one. That means a smaller feature set, but the parts a real product can't get wrong are solid:

1. **Access is enforced, not just hidden.** Sharing is only useful if it is trustworthy.
2. **Content is safe.** Imported Word files and pasted HTML are untrusted input.
3. **Work is never silently lost.** Autosave plus two people editing is the classic way to destroy someone's changes.

Breadth (comments, real-time cursors, attachments) was cut to pay for that depth.

## System

```
Browser ── React SPA (Vite, Tiptap) ──┐
                                      │  same origin: /api/*  (JWT bearer)
                     ┌────────────────▼─────────────────┐
                     │ FastAPI (one Docker image)        │
                     │ routers → services → crud → models│ ──▶ PostgreSQL
                     │ also serves the built SPA         │     (Neon in prod,
                     └───────────────────────────────────┘      postgres:16 locally)
```

| Layer | Choice | Why |
|---|---|---|
| Editor | Tiptap v3 (ProseMirror) | Real document model, schema-constrained output, StarterKit covers every required format |
| Frontend | React 19, Vite, TypeScript strict, Tailwind v4 | Fast to build, typed client mirrors the API contract |
| Backend | FastAPI, SQLAlchemy 2 async, Alembic, Pydantic v2 | My production stack: strict layering, migrations in git |
| Storage | PostgreSQL | Relational sharing data, atomic conditional updates, unique constraints |
| Deploy | One image on Render free + Neon free Postgres | Reviewers pay nothing; same image locally and in prod |

## Key decisions

**1. Store sanitized HTML, not editor JSON.**
HTML is what Tiptap reads and writes natively, what file imports produce (`markdown`, `mammoth`) and what export needs. The server sanitizes it with an nh3 (Rust `ammonia`) allowlist that matches exactly what the editor can produce: paragraphs, headings 1–3, bold/italic/underline/strike, lists, blockquote, code, links (http/https/mailto only). Everything else, including scripts, event handlers, `style`, iframes and `javascript:`/`data:` URLs, is stripped on every save and import. The client is never trusted.

**2. One place decides access.**
`services/access.py` resolves a user's role on a document (`owner`, `editor`, `viewer` or none) and every endpoint goes through it.
- No relationship → **404**, never 403, so you can't tell whether a document ID exists.
- Viewer trying to write → **403**.
- Only the owner can share, change roles, revoke or delete.

The frontend mirrors roles only to hide controls. Tests assert each rule against the API.

**3. Optimistic concurrency instead of real-time collaboration.**
Every save sends the `version` it was based on. The server runs one atomic `UPDATE … WHERE id = :id AND version = :v`. If someone else saved first, it returns **409 VERSION_CONFLICT** with the current document. The editor pauses autosave and asks: **Load latest** or **Keep mine**. This is the cheapest *correct* answer to "two people edit the same document". Last-write-wins would silently destroy work. Real-time co-editing (CRDTs) is the right long-term answer but is days of work.

**4. Import converts files into documents.**
`.txt`, `.md` and `.docx` (up to 5 MB) become a new editable document with headings and lists preserved. I chose this over storing attachments because it is more useful in an editor, and because free hosting has no persistent disk. Hardening found in review:
- the size limit is checked before the body is parsed
- `.docx` uncompressed size is capped (zip bombs)
- conversion runs off the event loop
- the resulting HTML must fit the same 1 MB content limit as an edit

**5. Same image everywhere.**
A multi-stage Dockerfile builds the SPA and serves it from FastAPI, so there is one origin, no CORS and one service to deploy. The container migrates the database on start and seeds demo data idempotently. Secrets come only from env. In `APP_ENV=prod` the app refuses to start with a missing or weak `JWT_SECRET`.

## Data model

```
users (id, email unique + lowercase check, name, password_hash)
documents (id, owner_id → users, title ≤ 200, content_html ≤ 1 MB, version, timestamps)
document_shares (document_id → documents, user_id → users, role viewer|editor, unique(document_id, user_id))
```

## What I cut and why

| Cut | Why | What I'd do next |
|---|---|---|
| Real-time co-editing and presence | Days of work (CRDT, websockets, presence); conflicts are already handled safely | Yjs + Hocuspocus, presence avatars |
| Comments / suggestions | Needs anchoring to text ranges that survive edits | Tiptap comment marks + a comments table |
| File attachments | Free host has no persistent disk; import covers the product need | Object storage (S3/R2) + attachments table |
| Signup, password reset | Brief allows seeded users | OIDC / magic link |
| Version history | Stretch item; kept time for quality | Snapshot table on save + restore |

Known shortcuts are tracked in [docs/tech-debt.md](docs/tech-debt.md): JWT in localStorage, no login rate limit, a millisecond revoke-vs-write race.

## Quality

- **46 backend tests** on real Postgres, with the schema built by the actual Alembic migration.
- **One Playwright journey** against the real stack: create → format → rename → reload → share → editor edits → viewer read-only → import.
- Every change went through an independent review and a written audit before commit ([docs/logs/](docs/logs/)).
