# Ajaia Docs

[![CI](https://github.com/SaiffMoh/ajaia-docs/actions/workflows/ci.yml/badge.svg)](https://github.com/SaiffMoh/ajaia-docs/actions/workflows/ci.yml)

A lightweight collaborative document editor: write rich-text documents, import files, and share them with teammates as **viewers** or **editors**.

**Live app:** _LIVE_URL_ (free hosting: the first request after 15 idle minutes can take ~1 minute while the server wakes up)

| Demo account | Password | What to try |
|---|---|---|
| `alice@ajaia.test` | `Password123!` | Owns the seeded documents. Create, format, import, share. |
| `bob@ajaia.test` | `Password123!` | Has **editor** access to "Welcome to Ajaia Docs". |
| `carol@ajaia.test` | `Password123!` | Has **viewer** access to "Q3 Planning notes" (read-only). |

The login page has one-click buttons for each account.

## What works

- **Documents:** create, rename (click the title), edit, delete (owner only), reopen. Autosaves about 1 second after you stop typing.
- **Rich text:** bold, italic, underline, H1–H3, bullet and numbered lists, undo/redo, keyboard shortcuts.
- **File import:** `.txt`, `.md` and `.docx` up to 5 MB become a new editable document, keeping headings, lists and emphasis. Other types are rejected with a clear message.
- **Sharing:** the owner shares by email or by picking a teammate, as Viewer or Editor, and can change or revoke access. The home page separates **My documents** and **Shared with me** (with owner and role badge). Viewers get a read-only editor.
- **Never losing work:** if two people save the same version, the second save gets a conflict instead of silently overwriting. The editor offers **Load latest** or **Keep mine**.
- **Safety:** all stored HTML is sanitized on the server against an allowlist (on save and on import). People without access get "not found", so document IDs can't be probed.
- **Extras:** export to Markdown or HTML, light and dark theme.

Deliberately not built (see [ARCHITECTURE.md](ARCHITECTURE.md#what-i-cut-and-why)): real-time co-editing, comments, file attachments, signup.

## Run locally

**Option A: one command (Docker)**
```bash
docker compose up --build
# open http://localhost:8200
```
Postgres starts, the app container migrates the database, seeds the demo accounts and serves the app.

**Option B: dev mode (hot reload)**

Prerequisites: Docker, Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 24.
```bash
docker compose up -d db                      # Postgres on localhost:5462

cd backend
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8200   # API + seed, docs at /api/docs

cd ../frontend
npm install
npm run dev                                  # http://localhost:5280 (proxies /api to :8200)
```

## Tests

```bash
cd backend && uv run pytest -q        # 46 tests, real Postgres (ajaia_test DB), schema built by Alembic

cd e2e && npm install
npx playwright install chromium       # first time only
npx playwright test                   # full user journey against the running app (no mocks)
```

- **Backend tests** cover access rules (stranger 404, viewer 403, only owners share/delete), version conflicts, sanitization (`<script>`, event handlers, `javascript:`/`data:` links, iframes), imports (md/docx/txt, wrong type, too large, empty, zip bomb), auth (bad token, missing `exp`, prod secret check).
- **E2E test** (`e2e/tests/core-flow.spec.ts`): Alice creates and formats a doc, renames it, reloads to check persistence, shares with Bob (editor) and Carol (viewer); Bob finds it under "Shared with me" and edits; Carol sees the edit read-only; Carol imports a Markdown file.

## Deploy

One Docker image serves both the API and the built frontend. It runs on a Render free web service with Neon free Postgres ([ADR-0001](docs/decisions/0001-single-image-render-neon.md)).

1. Create a Neon project and copy the connection string.
2. On Render: **New → Blueprint**, select this repo (`render.yaml` is picked up).
3. Paste the Neon string as `DATABASE_URL`. `JWT_SECRET` is generated, `APP_ENV=prod` refuses to start without a strong secret.

On start the container runs `alembic upgrade head`, seeds the demo data and starts the server.

## Project layout

```
backend/    FastAPI app (routers → services → crud → models), Alembic, pytest
frontend/   React + Vite + TypeScript + Tailwind + Tiptap
e2e/        Playwright journey test against the real stack
docs/       plan, ADRs, tech debt, build and audit logs, screenshots
```

## Documents in this submission

- [ARCHITECTURE.md](ARCHITECTURE.md): what I prioritised and why, design decisions, what I cut.
- [AI_WORKFLOW.md](AI_WORKFLOW.md): how AI was used, what I changed or rejected, how I verified it.
- [SUBMISSION.md](SUBMISSION.md): exactly what is included.
