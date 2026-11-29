# Submission: Ajaia Docs

**Candidate:** Saifeldin Ahmed · **Role:** AI-Native Full Stack Developer

## Links

| What | Where |
|---|---|
| Live app | _LIVE_URL_ |
| Source code | https://github.com/SaiffMoh/ajaia-docs (also in this Drive folder) |
| Walkthrough video | see `VIDEO_URL.txt` |

The app runs on free hosting: the first request after 15 idle minutes can take about a minute while the server wakes up.

## Test accounts

| Account | Password | Set up to show |
|---|---|---|
| `alice@ajaia.test` | `Password123!` | Owner of the demo documents and the "Product launch" project |
| `bob@ajaia.test` | `Password123!` | **Editor** of "Welcome to Ajaia Docs" (direct share) and of "Product launch" (project member) |
| `carol@ajaia.test` | `Password123!` | **Viewer** of "Q3 Planning notes" (direct share) and of "Product launch" (project member) |

The login page has one-click buttons for these. To create your own account, use **Create account** with invite code **`ajaia-review-2026`**.

**Fastest way to see sharing:** sign in as Alice in one browser and Bob in a private window, then open "Welcome to Ajaia Docs" in both. You will see each other's avatar. Edit as Bob, and Alice gets "Bob updated this document · Load changes".

## What is included

| Item | File |
|---|---|
| Source code | `backend/` (FastAPI), `frontend/` (React + Tiptap), `e2e/` (Playwright) |
| Setup and run instructions | [README.md](README.md) |
| Architecture note | [ARCHITECTURE.md](ARCHITECTURE.md) |
| AI workflow note | [AI_WORKFLOW.md](AI_WORKFLOW.md) |
| This list | [SUBMISSION.md](SUBMISSION.md) |
| Walkthrough video link | `VIDEO_URL.txt` |
| Screenshots (real app, light/dark, desktop/mobile) | [docs/screenshots/](docs/screenshots/) |
| Build evidence | [docs/PLAN.md](docs/PLAN.md) (contracts), [docs/logs/](docs/logs/) (task logs, audits, AI log), [docs/decisions/](docs/decisions/) (ADRs), [docs/tech-debt.md](docs/tech-debt.md) |
| CI | `.github/workflows/ci.yml` (backend tests on Postgres, frontend build, Docker build) |

## What works end to end

_FILLED_AFTER_FINAL_AUDIT_

## What is incomplete or deliberately cut

_FILLED_AFTER_FINAL_AUDIT_

## What I would build next with 2–4 more hours

_FILLED_AFTER_FINAL_AUDIT_
