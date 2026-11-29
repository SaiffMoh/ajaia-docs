# Ajaia Docs

[![CI](https://github.com/SaiffMoh/ajaia-docs/actions/workflows/ci.yml/badge.svg)](https://github.com/SaiffMoh/ajaia-docs/actions/workflows/ci.yml)

A lightweight collaborative document editor: write rich-text documents, import files, share them with teammates as **viewers** or **editors**, group them in shared **projects**, and see who else is in the document.

**Live app:** https://ajaiadocs-paapo1lb.back4.app  (free container hosting; a scheduled health ping keeps it awake, but if it was idle the first request can take a few seconds)

| Demo account | Password | Set up to show |
|---|---|---|
| `alice@ajaia.test` | `Password123!` | Owns the demo documents and the "Product launch" project |
| `bob@ajaia.test` | `Password123!` | **Editor** of "Welcome to Ajaia Docs" (direct share) and of "Product launch" (project) |
| `carol@ajaia.test` | `Password123!` | **Viewer** of "Q3 Planning notes" (direct share) and of "Product launch" (project) |

The login page has one-click buttons for each account. New accounts: **Create account** with invite code `ajaia-review-2026`.

![Editor](docs/screenshots/editor-light-desktop.png)

## What works

**Documents and editing**
- Create, rename (click the title), edit, delete (owner only), reopen. Autosaves about 1 second after you stop typing.
- Rich text: bold, italic, underline, H1–H3, bullet / numbered / check lists, quote, code block, divider, links, highlight, text alignment, 4 font families, font sizes, tables, undo/redo, keyboard shortcuts, word and character count.
- Export to Markdown or HTML. Light and dark theme.

**Files**
- Import `.txt`, `.md` or `.docx` (up to 4 MB) as a new editable document, keeping headings, lists and emphasis. Other types are rejected with a clear message.

**Sharing and projects**
- Share a document by email or teammate picker as Viewer or Editor; change or revoke access.
- **Projects:** a shared folder. Members (viewer/editor) get access to every document inside. A person's role is the highest of: owner, direct share, project role. Every document shows *how* you have access ("Editor · via project Product launch", "Viewer · shared directly").
- Home page separates **My documents** and **Shared with me**; projects in the sidebar.

**Never losing work**
- Two people saving the same version: the second gets a conflict, not a silent overwrite. The editor offers **Load latest** or **Keep mine**.
- **Presence:** avatars of who else has the document open, and whether they are editing.
- **Live updates:** when someone else saves and you have no unsaved changes, a bar offers "Bob updated this document · Load changes".
- **Version history:** browse earlier versions, preview, restore. A restore is itself a new version, so it can be undone.

**AI assist** (optional, free models)
- Summarize, improve selection, make shorter, continue writing. Results appear in a panel with Insert / Replace / Copy.
- OpenRouter first, Groq as fallback. If both are out of credits or rate-limited, the menu says AI is unavailable and the editor keeps working.

**Safety**
- All stored HTML is sanitized on the server against an allowlist (save, import, restore and AI output); inline styles are limited to alignment, font family and size, each value checked against a fixed list.
- People without access get "not found", so document IDs can't be probed. Viewers can't write, even by calling the API directly.
- Invite-gated signup, login and signup rate limits, AI per-user and daily caps.

**Deliberately not built:** real-time co-editing (CRDT), comments, file attachments, email verification. See [ARCHITECTURE.md](ARCHITECTURE.md#what-i-cut-and-why).

## Run locally

**Option A: one command (Docker)**
```bash
docker compose up --build
# open http://localhost:8200
```
Postgres starts; the app container migrates the database, seeds the demo accounts and serves the app.

**Option B: dev mode (hot reload)**

Prerequisites: Docker, Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 24.
```bash
docker compose up -d db                            # Postgres on localhost:5462

cd backend
cp .env.example .env                               # optionally add AI keys + INVITE_CODE
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8200   # API + seed, docs at /api/docs

cd ../frontend
npm install
npm run dev                                        # http://localhost:5280 (proxies /api to :8200)
```

## Tests

```bash
cd backend && uv run pytest -q     # 159 tests, real Postgres (ajaia_test DB), schema built by Alembic

# E2E: start the API with raised login limits (the suite signs in many times a minute), plus Vite
cd backend && LOGIN_RATE_LIMIT_PER_MINUTE=1000 REGISTER_RATE_LIMIT_PER_10_MINUTES=1000 uv run uvicorn app.main:app --port 8200
cd frontend && npm run dev
cd e2e && npm install && npx playwright install chromium && npx playwright test
```

- **Backend (159):** access rules (stranger 404, viewer 403, project inheritance, highest role wins, removed member 404), version conflicts, history (coalescing, restore, 50 cap, foreign version 404), presence, projects, sanitization attack vectors, imports (wrong type, too large, empty, zip bomb), AI (provider fallback, unhealthy marker, rate/daily limits, no secrets in errors, output sanitized; HTTP mocked), signup and rate limits, auth.
- **E2E (8, real stack, no mocks):** core flow (create → format → rename → reload → share → editor edits → viewer read-only → import); two browsers (presence → "updated" bar → history restore); project membership inheritance; invite signup; screenshot runs in light/dark × desktop/mobile.
- **CI:** GitHub Actions runs the backend suite on Postgres, the frontend build and the Docker build on every push.

## Deploy

One Docker image serves both the API and the built frontend; the database is Neon free Postgres. The app only needs env vars, so it moves between hosts without code changes ([ADR-0001](docs/decisions/0001-single-image-render-neon.md)).

**Container host (live: Back4app Containers, free, no card)**
1. New app → deploy from GitHub → this repo, root `./`, port `8200` (the `Dockerfile` is picked up).
2. Env vars: `DATABASE_URL` (Neon), `JWT_SECRET` (≥ 32 random bytes), `APP_ENV=prod`, `INVITE_CODE`, `SEED_DEMO=true`, optionally `OPENROUTER_API_KEY` / `GROQ_API_KEY` (+ `OPENROUTER_MODEL=openrouter/free`, `GROQ_MODEL=openai/gpt-oss-20b`).
3. On start the container runs `alembic upgrade head`, seeds demo data idempotently and starts uvicorn. `APP_ENV=prod` refuses to start with a weak `JWT_SECRET`.

`render.yaml` (Render Blueprint) and `scripts/deploy_hf.sh` (Hugging Face Space) are kept for hosts that offer free containers on your account.

**Serverless (Vercel, free, never sleeps)**
`vercel.json` builds `frontend/` to the CDN and runs `api/index.py` (the same FastAPI app) as a Python function. Set the same env vars with `SEED_DEMO=false`; run `alembic upgrade head` against Neon from your machine or CI, since migrations don't run at cold start. On Vercel the DB pool is disabled (`NullPool`) and uploads are capped at 4 MB (Vercel's 4.5 MB body limit).

**Keep-alive:** `.github/workflows/keepalive.yml` pings `/api/health` every 10 minutes so the free container doesn't sleep during review.

## Project layout

```
backend/    FastAPI app (routers → services → crud → models), Alembic, pytest
frontend/   React + Vite + TypeScript + Tailwind + Tiptap
e2e/        Playwright journeys against the real stack
docs/       plan + contracts, ADRs, tech debt, build/audit/AI logs, screenshots
```

## Documents in this submission

- [ARCHITECTURE.md](ARCHITECTURE.md): what I prioritised and why, design decisions, what I cut.
- [AI_WORKFLOW.md](AI_WORKFLOW.md): how AI was used, what I changed or rejected, how I verified it.
- [SUBMISSION.md](SUBMISSION.md): exactly what is included.
