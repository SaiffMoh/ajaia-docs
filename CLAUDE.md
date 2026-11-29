# CLAUDE.md – Ajaia Docs build rules

Read this before every task. Scope, API contract and test list: [docs/PLAN.md](docs/PLAN.md). This file holds the rules that must never be broken.

## Project in one paragraph
A lightweight collaborative document editor (Google-Docs-inspired) built as a 4-hour take-home (started 16:51, hard stop ~20:45). Seeded users sign in, write rich-text documents, import `.txt/.md/.docx` files as new documents, and share documents as **viewer** or **editor**. Depth over breadth: correct access control, safe content handling, and never losing work (autosave + version conflicts).

## Stack
- **Backend** (`backend/`): Python 3.12, FastAPI, SQLAlchemy 2 async (asyncpg), Alembic, Pydantic v2, PyJWT, bcrypt, nh3, mammoth, markdown. `uv` for deps, pytest + httpx.
- **Frontend** (`frontend/`): React 19 + Vite + TypeScript strict, Tailwind v4, React Router, Tiptap v3 (StarterKit includes underline).
- **Deploy:** one Docker image (Vite build served by FastAPI, SPA fallback). Back4app (Docker) and Vercel (serverless), Neon free Postgres ([ADR-0001](docs/decisions/0001-single-image-render-neon.md)).

## Ports (dev)
The machine runs other projects on the default ports, so this project uses its own.

| Service | URL / port |
|---|---|
| Postgres (compose) | `localhost:5462` user/pass/db `ajaia` (test DB `ajaia_test`) |
| API | http://localhost:8200 · docs at `/api/docs` |
| Vite dev | http://localhost:5280 (proxies `/api` → 8200) |

## Demo logins
`alice@`, `bob@`, `carol@ajaia.test`, password `Password123!`. Seeded only when `SEED_DEMO=true`. Signup needs `INVITE_CODE` (local: `ajaia-review-2026`).

## Optional env
AI assist: `OPENROUTER_API_KEY`, `GROQ_API_KEY` (+ `*_MODEL`, `AI_*` limits). Keys live only in `backend/.env` (git-ignored) and the hosting dashboard's env vars. Live AI calls in development: one per provider, everything else uses the mocked transport.

## Commands
```
docker compose up -d db                               # postgres (+ ajaia_test)
cd backend && uv sync && uv run alembic upgrade head  # migrate
cd backend && uv run uvicorn app.main:app --reload --port 8200
cd backend && uv run pytest -q                        # tests (uses ajaia_test; set TEST_DATABASE_URL for a private DB when agents run in parallel)
# e2e needs raised auth limits (the suite signs in many times a minute):
cd backend && LOGIN_RATE_LIMIT_PER_MINUTE=1000 REGISTER_RATE_LIMIT_PER_10_MINUTES=1000 uv run uvicorn app.main:app --port 8200
cd e2e && npx playwright test                         # 8 journeys against the real stack (API :8200 + Vite :5280)
cd frontend && npm install && npm run dev             # http://localhost:5280
cd frontend && npm run build && npx tsc --noEmit
docker compose up --build                             # full stack in one image on :8200
```
- **Adding a frontend dependency on Windows:** the Windows npm drops an optional peer (`@floating-ui/dom`) that Linux `npm ci` requires, which breaks CI and the Docker build. Regenerate the lockfile in Linux:
  `docker run --rm -v "<frontend dir>:/w" -w /w node:24-alpine npm install --package-lock-only --ignore-scripts`

_Whoever changes a command updates it here._

## Skills (vendored in `.claude/skills/`, git-ignored; sources in its README)
Use them when the task matches:
- **UI design:** `frontend-design` (aesthetic direction) and `emil-design-eng` (interaction polish, motion taste).
- **Edge-case stress tests:** `break-ui` (very long titles, empty lists, error states, 390px).
- **Polish pass before shipping:** `impeccable` (audit → polish).
- **Accessibility:** `accessibility-engineering` (WCAG AA: focus, labels, contrast, keyboard).
- **Security:** `security-and-hardening` (auth, sharing, uploads, HTML sanitization).
- **API design:** `api-and-interface-design` (new endpoints, error contract).

Skills are guidance, not authority: CLAUDE.md rules win on conflict.

## How we work: orchestration
- **The main session (Opus) orchestrates.** It plans, splits work into tasks, briefs sub-agents, reviews their output, live-checks the integration, commits, and writes the daily log. It writes little code itself.
- **Model choice:**
  - **Opus:** correctness-critical work: auth, access control (`services/access.py`), sharing, sanitization, optimistic concurrency, import parsing, and the `docs-reviewer` review.
  - **Sonnet:** UI, styling, CRUD screens, docs. **Sonnet builds, Opus reviews.**
  - **Haiku:** read-only searches and log write-ups.
- **Token-saving defaults:** reviewers get the diff and the plan section, not an open-ended exploration. Run targeted tests during work; the full suite once per task before commit. Lower effort for simple tasks.
- **Parallel sub-agents** work in separate folders and are told exactly which paths they own. **Sub-agents never commit.** The main session commits after the audit (conventional commits).
- Each sub-agent brief names the plan section, the paths it owns, the acceptance criteria and the live-test steps.

### Main-agent audit (mandatory before any commit)
A sub-agent saying "done" is not evidence. The main session independently audits every task:
1. **Code review:** read the diff against these rules (layering, access, sanitization, concurrency, error envelope, no secrets). For backend access/sharing/sanitize code, also run the `docs-reviewer` agent.
2. **Re-run checks yourself:** install, build, type-check, tests. Don't trust reported results.
3. **Live test yourself:** exercise the feature over HTTP and in the browser (Playwright), including at least one path the sub-agent didn't test. Save screenshots.
4. **Verify the docs:** task log exists and is accurate; commands here work as written; shortcuts are in `docs/tech-debt.md`.
5. **Write the audit** to `docs/logs/NN-<task>-audit.md`: what was checked, commands + results, findings (blocker / should-fix / nit), fixes made or sent back, verdict (accepted / accepted with debt / rejected).
6. Fix small findings directly; send larger ones back to the same sub-agent (it keeps its context). **Commit only after "accepted"**, referencing the audit file.

## Live testing (mandatory, every task)
Unit tests are not enough. Every feature is verified in the running app before it's called done:
1. **Backend:** hit new endpoints over HTTP: happy path, a validation error (standard envelope), and an access failure (404 stranger / 403 viewer).
2. **Frontend:** drive it with Playwright: real clicks, check the result, screenshots at **desktop (1366px)** and **mobile (390px)**, saved to `docs/screenshots/<task>-<what>.png` and referenced in the task log.
3. If something can't be live-tested yet, say so in the log. Never claim "works" without having seen it work.
4. Stop the servers you start. A stale server on a port can serve old code.

## Documentation and logging (mandatory)
- **Per task:** the sub-agent writes `docs/logs/NN-<task>.md`: what was built, files touched, decisions, how it was live-tested (screenshots), known gaps, next step. One file per task, so parallel agents never edit the same log.
- **Per day:** the main session keeps `docs/logs/00-ai-log.md` (timeline, AI usage, what was changed or rejected). It is the source for `AI_WORKFLOW.md`.
- **Decisions:** architecture choices get an ADR in `docs/decisions/`. Shortcuts go to `docs/tech-debt.md`.

## Architecture rules (non-negotiable)
1. **Layers:** routers → services → crud → models. Routers hold no queries or access logic. Services own the transaction and raise `AppError` subclasses, never `HTTPException`. CRUD never commits.
2. **Access control lives in one place:** `services/access.py` resolves a user's role on a document (`owner | editor | viewer | None`). No relationship → **404** (don't leak existence). Viewer writing → **403**. Only the owner shares or deletes.
3. **Stored HTML is always sanitized server-side** with the nh3 allowlist in `core/sanitize.py`, on save and on import. The client is never trusted.
4. **Optimistic concurrency:** every title/content PATCH sends `version`; the update is one atomic conditional `UPDATE … WHERE version = :v`. Stale → `409 VERSION_CONFLICT` with the current document in `details`. Never silently overwrite.
5. **Errors:** `{"error": {"code": "UPPER_SNAKE", "message": "...", "details": {}}}`. The frontend switches on `code`, never on the message.
6. Input schemas use `extra="forbid"`. Limits (title 200 chars, content 1 MB, upload 5 MB) live in `core/config.py`, not inline.
7. **Frontend data access** goes through `frontend/src/lib/api.ts`; never `fetch` directly in components. Types mirror backend schemas in `src/lib/types.ts`.
8. Secrets only from env. Never commit `.env`. Never log tokens or passwords.
9. Every model change ships with a reviewed Alembic revision. Linear history.

## AI attribution
Unlike client projects, this is an assessment of AI-native work: AI usage stays visible and documented (`AI_WORKFLOW.md`). Commit messages follow conventional commits.
