# AI workflow note

## Tools

| Tool | Used for |
|---|---|
| **Claude Code, Opus (main session)** | Orchestrator: research, scope, API contracts, agent briefs, audits, integration, e2e tests, sanitizer, CI, docs |
| **Opus sub-agents** | Correctness-critical backend: auth, access control and project inheritance, sharing, concurrency, version history, AI provider fallback, signup; plus two independent **reviewer** runs |
| **Sonnet sub-agents** | Frontend: editor, presence/history UI, AI panel, projects UI, formatting pack, dark mode, layout passes |
| **Vendored skills** | `frontend-design` and Emil Kowalski's `emil-design-eng` (UI taste), `impeccable` + `break-ui` (polish, edge cases), `security-and-hardening` (reviews) |
| **Project rules** | `CLAUDE.md` (layering, access, sanitization, concurrency, audit-before-commit, live testing) and a custom `docs-reviewer` agent in `.claude/agents/` |

This is the setup I use on client projects:
- The main session plans and audits.
- The strongest model builds and reviews anything security-relevant.
- A cheaper model builds UI.
- **Agents never commit.**

## How the work was organised

1. **Contract first.** Before any code, I wrote [docs/PLAN.md](docs/PLAN.md) with scope, data model, every endpoint and error code, access rules and the test list. Each later phase (presence/history/AI, projects/formatting, signup) got its own contract section with an **ownership table**, so up to four agents could build at once without talking to each other:
   - separate files
   - additive-only edits to shared files
   - separate test databases
   - no concurrent dev servers
2. **Build → independent review → main-session audit → commit.** Every commit references an audit file with what I re-ran myself, findings and a verdict ([docs/logs/](docs/logs/)).
3. **A running AI log** ([docs/logs/00-ai-log.md](docs/logs/00-ai-log.md)) records decisions, rejections and incidents as they happened. This note is distilled from it.

## Where AI materially sped things up

- **Parallel build from contracts.** The core backend (≈1,000 lines, 35 tests) landed in about 11 minutes, and frontend/backend integration passed on the first real run. In total: ~5,300 lines of app code, 159 backend tests and 8 browser journeys in one afternoon.
- **Research that changed decisions:**
  - Free container hosts have no persistent disk and Render's free Postgres expires, so the database went to Neon and uploads became documents.
  - Tiptap v3 bundles Underline.
  - mammoth output isn't sanitized, so all HTML goes through a server-side allowlist.
  - The Groq account's real model list made the planned Llama model unusable.
- **Test volume.** Behaviour-named tests for every access rule, attack vector and failure mode, which I would not have written by hand in the timebox.

## What I changed or rejected

**Two independent Opus reviews found 8 real issues** in code another Opus agent wrote, which already passed its own tests:

| Finding | Decision |
|---|---|
| Import skipped the content limit, so a large `.txt` created a document whose every autosave failed and edits could never be saved | Fixed |
| Login was faster for unknown emails, leaking which accounts exist | Fixed: always run bcrypt |
| Known default JWT secret, so tokens could be forged if the env var was missing | Fixed: prod refuses to start |
| Upload size checked after spooling; no zip-bomb guard; conversion blocked the event loop | Fixed |
| Sanitizer turned `<input type="password">` into a bare text `<input>`, so a fake password box could appear in version preview or the AI panel | Fixed: every input is forced to a disabled checkbox |
| Project owner couldn't remove a departed member's document from the project | Fixed |
| Old snapshots restored and previewed without re-sanitizing | Fixed |
| Revoke-vs-write race (millisecond window) | **Deferred** to tech debt |

**My own audit:**
- **Rejected "done" without evidence.** The frontend agent had verified against a mocked API. I wrote and ran real end-to-end tests instead and deleted the mocked screenshots so none are presented as real.
- **Rejected UI from screenshots.** I sent the UI back several times:
  - a heavy focus border around the page, glyphs instead of icons, no dialog focus trap
  - later, a header that overflowed at 1366px, which became the "More actions" layout
- **Pushed back on scope.** When asked for projects and folders, I proposed the version that deepens sharing (inheritance through the same access engine, with tests) rather than a filing cabinet. I also kept signup **invite-gated**, because the live URL carries AI keys.
- **Wrote the security boundary myself.** I extended the sanitizer for the formatting pack: style values validated against fixed lists, plus 31 tests.
- **Rejected tool defaults:**
  - Neon's onboarding wanted to install a CLI and rewrite config; the app only needs `DATABASE_URL`.
  - The AI model defaults were replaced after listing what the Groq account actually serves.
- **Fixed AI-introduced breakage:**
  - an npm lockfile vs Docker Node version mismatch
  - e2e failures that turned out to be the new login rate limit doing its job, solved with test-only env overrides; production limits unchanged

- **Deployment under changing free tiers.** Render asked for a card, and Hugging Face moved Docker and Python Spaces behind a paid plan. I rejected faking a GPU function to squeeze onto Hugging Face's free GPU tier. The same Dockerfile went live on Back4app with zero code changes, plus a Vercel serverless variant (NullPool, 4 MB upload cap). Every package was tested locally before pushing: the Space bundle, Hugging Face's exact dependency resolution with all 159 tests on those versions, and the Vercel entry point against Neon. Details in [ADR-0001](docs/decisions/0001-single-image-render-neon.md).

**Incidents, reported honestly:**
- An agent made ~9 live AI calls before my "minimal calls" instruction reached it. After that: mocked HTTP for every test, one live call per provider.
- One agent hit the account's weekly model limit mid-task. I checked its saved work by reading the code and re-running the suite; all three fixes and their tests were present.

## How I verified correctness, UX and reliability

1. **Re-ran everything myself** instead of trusting reports: 159 backend tests on a clean database, type-check, build.
2. **Independent reviews** with a fixed checklist (access, sanitization, concurrency, auth, limits, errors, tests) and file:line findings.
3. **Real end-to-end tests, no mocks:** three users, two browsers at once, roles, project inheritance, history restore, import, signup.
4. **Visual review** of real screenshots in light and dark, at desktop and mobile widths.
5. **Production parity:** built the actual Docker image and ran it against the real Neon database. CI builds it on every push.
6. **Minimal live AI checks:** one call per provider through the real code path.

**What AI did not decide:** scope and cuts, the conflict model, 404-vs-403, inheritance rules, storage format, hosting, invite-gated signup, and which review findings to fix or defer.
