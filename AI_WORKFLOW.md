# AI workflow note

## Tools

| Tool | Used for |
|---|---|
| **Claude Code, Opus (main session)** | Orchestrator: research, plan and API contract, sub-agent briefs, audits, integration, e2e test, docs. Wrote little product code itself. |
| **Opus sub-agents** | Correctness-critical code: the backend (auth, access control, sharing, sanitization, concurrency, import), plus an independent **reviewer** agent |
| **Sonnet sub-agent** | Frontend UI (React, Tiptap, styling, dark mode) |
| **Vendored skills** | `frontend-design` and Emil Kowalski's `emil-design-eng` to steer UI taste; `security-and-hardening` for the review |
| **Project rules** | `CLAUDE.md` (layering, access, sanitization and concurrency rules, audit-before-commit) and a custom `docs-reviewer` agent in `.claude/agents/` |

The same setup I use on client projects: the main session plans and audits, cheaper models build UI, the strongest model builds and reviews anything security-relevant, and **agents never commit**.

## Where AI materially sped things up

- **Contract first, then parallel build.** I wrote `docs/PLAN.md` (scope, data model, endpoints, error codes, access rules, test list) before any code. That let a backend agent and a frontend agent build at the same time without talking to each other. The backend (≈1,000 lines, 35 tests) landed in about 11 minutes; integration worked on the first real run.
- **Research.** Confirmed Render's free tier has no persistent disk and its Postgres expires in 30 days (→ Neon, and import-to-document instead of stored attachments), that Tiptap v3 StarterKit already includes Underline, and that mammoth's HTML is not sanitized (→ server-side allowlist).
- **Test volume.** 46 behaviour-named backend tests and a full Playwright journey, which I would not have written by hand in the timebox.

## What I changed or rejected

**Security and correctness, found by an independent Opus review** of code another Opus agent wrote, which already passed its own 35 tests:

| Finding | Decision |
|---|---|
| Import skipped the 1 MB content limit, so a large `.txt` created a document whose every autosave failed (413). The user could never save edits. | Fixed: one content check on create, import and edit |
| Login returned faster for unknown emails, leaking which accounts exist | Fixed: always run bcrypt against a dummy hash |
| JWT secret had a known default; if the env var were missing on Render, anyone could forge tokens | Fixed: `APP_ENV=prod` refuses to start with a missing or weak secret |
| Upload size checked only after the whole body was spooled; no `.docx` zip-bomb guard; conversion blocked the event loop | Fixed: Content-Length gate, uncompressed-size cap, thread pool |
| Sanitizer let `title`/`lang` attributes through | Fixed: explicit empty attribute set |
| Tests built the schema with `create_all`, so the real migration was never tested | Fixed: tests now run `alembic upgrade head` |
| Revoke-vs-write race (role checked a moment before the update) | **Deferred** to tech debt: millisecond window, low impact |

**My own audit:**
- **Rejected "it works" from the frontend agent.** It had only tested against a mocked API, so I wrote and ran a real end-to-end test against the live backend. I also deleted the mocked screenshots so none are presented as real.
- **Rejected default UI choices.** I sent the UI back with specific fixes: a heavy focus border around the whole page, text glyphs instead of icons, no focus trap in the share dialog, no scroll hint for the mobile toolbar. I also asked for dark mode with contrast checked in both themes.
- **Rejected the generic Neon setup.** Neon's onboarding wanted to install its CLI and rewrite config. The app only needs `DATABASE_URL`, so I skipped it.
- **Fixed a build break AI introduced.** The lockfile was generated with npm 11, but the Docker image used Node 22, so `npm ci` failed. I aligned the image to Node 24.

## How I verified correctness, UX and reliability

1. **I re-ran every check myself** instead of trusting agent reports: backend suite, type-check, build.
2. **Independent review:** a separate Opus reviewer with a fixed checklist (access, sanitization, concurrency, auth, limits, errors, tests) and file:line findings.
3. **Real end-to-end test** (`e2e/tests/core-flow.spec.ts`), no mocks: three users, the share roles, persistence after reload, viewer read-only and import.
4. **Visual check:** I read the screenshots (light and dark, desktop and mobile) and sent design fixes back.
5. **Production parity:** built the actual Docker image and ran it against the real Neon database before deploying.
6. **Written audit** before each commit, with findings and a verdict ([docs/logs/03-integration-audit.md](docs/logs/03-integration-audit.md)). The raw timeline is in [docs/logs/00-ai-log.md](docs/logs/00-ai-log.md).

**What AI did not decide:** scope and cuts, the conflict-handling model, the 404-vs-403 rule, the storage format, the hosting choice, and which review findings to fix or defer.
