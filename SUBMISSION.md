# Submission: Ajaia Docs

**Candidate:** Saifeldin Ahmed · **Role:** AI-Native Full Stack Developer

## Links

| What | Where |
|---|---|
| Live app | https://ajaia-docs-pink-theta.vercel.app (primary, always on) |
| Backup deployment | https://ajaiadocs-paapo1lb.back4.app (same Docker image; may take a few seconds to wake) |
| Source code | https://github.com/SaiffMoh/ajaia-docs (also in this Drive folder) |
| Walkthrough video | https://drive.google.com/file/d/1HGQnUrTMrA6YsOONFNNcn8WEcEC1qu6Y/view?usp=sharing (also in `VIDEO_URL.txt`) |

Both deployments use the same Neon database, so accounts and documents are identical on either URL.

**About the video:** it focuses on the product and key decisions; there wasn't room in five minutes for a full tour of the AI workflow. That part is documented in detail:
- [AI_WORKFLOW.md](AI_WORKFLOW.md): tools, how agents were organised, what was accepted, changed or rejected, how it was verified
- [docs/logs/00-ai-log.md](docs/logs/00-ai-log.md): the timeline as it happened
- [docs/logs/03-integration-audit.md](docs/logs/03-integration-audit.md) and [08-phase2-3-audit.md](docs/logs/08-phase2-3-audit.md): audit files with findings and verdicts
- [CLAUDE.md](CLAUDE.md) and [docs/PLAN.md](docs/PLAN.md): the rules and contracts the agents worked from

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

All verified by 159 backend tests, 8 Playwright journeys against the real stack, and by hand:

- **Documents:** create, rename, edit, autosave, reopen, delete (owner), with formatting preserved after reload.
- **Rich text:** bold, italic, underline, H1–H3, bullet/numbered/check lists, quote, code block, divider, links, highlight, alignment, 4 fonts, sizes, tables, word count.
- **Import:** `.txt`, `.md`, `.docx` (≤ 4 MB) → new editable document. Other types rejected with a clear message.
- **Sharing:** owner shares as Viewer or Editor, changes or revokes access. "My documents" vs "Shared with me", and every row shows *how* you have access.
- **Projects:** shared folders. Members inherit access to every document inside (highest role wins). The project owner can remove documents.
- **Persistence:** Postgres. Refresh-safe, formatting kept, sharing demonstrable with the seeded accounts.
- **Never losing work:** version conflicts (409 → Load latest / Keep mine), presence avatars, "Bob updated this document · Load changes", version history with restore.
- **AI assist:** summarize, improve, shorten, continue. OpenRouter → Groq fallback with clear "unavailable" states.
- **Accounts:** invite-gated signup alongside the seeded accounts; login and signup rate limits.
- **Engineering:** server-side sanitization, 404-not-403 for strangers, Docker image used locally and in prod, CI on every push, export to Markdown/HTML, light and dark theme.

## What is incomplete or deliberately cut

- **Real-time co-editing (CRDT) and live cursors:** replaced by conflict detection + presence + live-update bar + history, which make concurrent use safe without websockets.
- **Comments / suggestion mode:** not built.
- **File attachments:** uploads become documents instead (no persistent disk on free hosting).
- **Email verification and password reset:** signup is invite-gated instead.
- **Known shortcuts:** in-memory rate limits per process, JWT in localStorage, a millisecond revoke-vs-write race. All in [docs/tech-debt.md](docs/tech-debt.md).

## What I would build next with 2–4 more hours

1. **Real-time co-editing** with Yjs + Hocuspocus on top of the existing presence channel (live cursors, no more conflict prompts).
2. **Comments** anchored to text ranges, with @mentions that notify.
3. **httpOnly cookie sessions + Redis-backed rate limits**, to remove the two biggest pieces of security debt.
4. **Attachments** on object storage (S3/R2), shown inline in documents.
