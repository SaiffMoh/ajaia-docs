# AI working log (raw notes, source for AI_WORKFLOW.md)

Times are local (start 16:51).

## 16:40–16:51 Discovery (before timer-critical work)
- Claude Code (Opus) researched Ajaia (site + job posts) and read my own architecture doc, e-commerce playbook, CLAUDE.md files and git history, so the build follows my real conventions instead of generic defaults.
- Web research on hosting limits: Render free = ephemeral filesystem, 15-min spin-down, free Postgres expires in 30 days → chose Neon for Postgres; ruled out storing uploads on disk → import-to-document instead of attachments.
- Confirmed Tiptap v3 StarterKit already ships Underline (one dependency fewer).
- Confirmed mammoth output is not sanitized → server-side nh3 allowlist for every save and import.

## 16:51–17:00 Contract first
- I wrote CLAUDE.md (rules) and docs/PLAN.md (scope table, data model, full API contract with error codes, access rules, test list, timeline) before any code, so two agents could build in parallel without talking to each other.
- Decision: 404 (not 403) for documents you have no relationship to, to avoid ID probing.
- Decision: optimistic concurrency (version → 409) instead of real-time collaboration; it is the cheapest correct answer to "two people edit the same doc".

## 17:00 Parallel build
- Backend agent: Opus (access control, sanitization, concurrency are correctness-critical).
- Frontend agent: Sonnet (UI), reviewed afterwards by the main session.
- Main session meanwhile: Dockerfile (single image, SPA served by FastAPI), repo hygiene.

## 17:02 Backend landed (Opus agent, ~11 min, 35 tests)
- Main-session audit: re-ran the suite myself (35 passed), read access.py, sanitize.py, documents service. Access is centralised, PATCH is one compare-and-set UPDATE.

## 17:15 Independent Opus review → "accept with fixes"
The reviewer found real issues in code another Opus agent wrote and that passed its own tests:
- Import bypassed the 1 MB content limit → a big .txt would create a doc that can never be saved again (every autosave 413). **Accepted, fixed.**
- Login timing leaked which emails exist (bcrypt skipped for unknown users). **Accepted, fixed.**
- JWT secret had a known default → forgeable tokens if the env var is missing on Render. **Accepted:** prod refuses to start without a strong secret.
- Multipart body is spooled before the 5 MB check; no .docx zip-bomb guard; mammoth blocked the event loop. **Accepted, fixed** (Content-Length gate, uncompressed-size cap, threadpool).
- nh3 default generic attributes (title/lang) survived the allowlist. **Accepted.**
- Revoke-vs-write race (role checked before UPDATE). **Deferred** to tech-debt: millisecond window, low impact.
- Tests built schema with create_all, so the Alembic migration was never exercised. **Accepted.**

## 17:10 Frontend landed (Sonnet) → rejected its verification
- The agent's Playwright run was against a mocked API. Not accepted as evidence: I wrote `e2e/tests/core-flow.spec.ts` against the real API + DB and deleted the mocked screenshots.
- Sent UI back for round 2 with concrete fixes from its own screenshots (heavy focus border on the page, glyph icons, no dialog focus trap, no mobile scroll hint) + dark mode with inspiration references (Google Docs, Notion, iA Writer, Linear).
- Real e2e: 1 passed in 10.7 s on first full run (one selector fix in my own test).

## 17:15 Production parity
- Docker build failed: lockfile from npm 11 (Node 24) vs Node 22 image → `npm ci` mismatch on an optional peer. Fixed by aligning the image to Node 24 and regenerating the lock.
- Ran the prod image against Neon with APP_ENV=prod: migrations, seed, login, SPA fallback all OK. Neon's pooler works with asyncpg (repeated prepared statements tested).
- Rejected Neon's onboarding prompt (install CLI, neon.ts, rewrite config): the app only needs DATABASE_URL.

## 17:23 Phase 2 contract, four agents in parallel
- Wrote the Phase 2 contract (presence, version history, AI assist with provider fallback) with an ownership table so two backend (Opus) and two frontend (Sonnet) agents can work at once: separate files, additive-only edits to shared registration files, separate test DBs, no concurrent Vite dev servers (Vite's command lock collided earlier).
- Main session: CI (pytest on Postgres, frontend build, docker build) + README badge.

## 17:25–17:45 Phase 2/3 agents report
- B1 (Opus) presence + versions: 63 tests. Good judgement call it made on its own: a restore always inserts a new snapshot, so the replaced state stays restorable.
- F1 (Sonnet) presence + history UI: flagged its own gap (restore silently discards unsaved edits) → sent back, now an inline confirm.
- F2 (Sonnet) AI UI, then formatting pack.
- B2 (Opus) AI backend: provider fallback, 5-min unhealthy marker on 401/402/403, per-user rate limit, prompt treats document as data, output sanitized.
- **Model choice corrected by checking reality:** the planned `llama-3.3-70b` doesn't exist on the user's Groq account (listed models via the API, which costs no tokens) and the OpenRouter llama `:free` variant returns 404. Switched defaults to `openrouter/free` and Groq `openai/gpt-oss-20b`.
- **Quota discipline:** user asked for minimal live AI calls. B2 had already made ~9 live calls before the instruction arrived; reported honestly. From then on: one call per provider, mocked transport for everything else.
- User asked for projects + more formatting. I pushed back on breadth (brief rewards depth), proposed the version that deepens the sharing story (projects as role inheritance through the same access engine). User agreed.
- Main session wrote the sanitizer extension myself (security boundary): style limited to text-align/font-family/font-size with each value validated against a fixed list; script/style/iframe dropped with content. 26 tests.

## 17:50–18:05 Phase 3 integration + second independent review
- E2E grew to 3 journeys (core flow; two-browser presence → "updated" bar → history restore; project membership inheritance). First run: 2/3 passed; the failure was my own over-broad selector (two "via project" badges), app behaviour was correct.
- Second Opus review (phase 2/3 backend): accept with 3 should-fixes, again real:
  1. Sanitizer: dropping a non-checkbox `type` left a bare `<input>` = text field → a malicious editor or a prompt-injected AI reply could render a fake password box in version preview / AI panel. **Fixed (mine):** every `<input>` is forced to a disabled checkbox.
  2. Project owner couldn't detach a removed member's document from their project. **Fixed (B1).**
  3. Snapshot HTML restored/previewed without re-sanitizing (baseline snapshots predate the allowlist). **Fixed (B1).**
  Nits taken: case-insensitive prompt delimiters + a global daily AI cap (B2), font-family rebuilt from parsed names, merged-cell colwidth, seed no longer re-adds removed members.
- Live AI check: exactly one call per provider (OpenRouter via the full API path, Groq direct). Both OK.
- Visual review of real screenshots: header overflow (Share wraps, title truncated, 8 controls in one row) → sent a layout pass using the impeccable + break-ui skills with a concrete target hierarchy.

## 18:05–18:20 Final verification, docs, CI fix
- B1 hit the account's weekly model limit mid-task. Verified its saved work myself (code + tests present), full suite on a clean DB: 159 passed.
- Added a signup e2e journey. First full e2e run: 2 failures were the new login rate limit (10/min/IP) correctly blocking the test suite → e2e API runs with raised limits via env; production defaults unchanged. Re-run: 8/8.
- Secret scan before push: one regex hit was a placeholder key in a test; checked every tracked file against the real AI keys and the Neon password: none present.
- CI caught what local runs couldn't: `npm ci` on Linux failed because the Windows npm dropped an optional peer from the lockfile after agents added packages. Regenerated the lockfile inside a Linux container, verified `npm ci` + Docker build, smoke-tested the image against Neon (migrations 0002/0003 applied), and documented the gotcha in CLAUDE.md.
- Docs pass: README, ARCHITECTURE, AI_WORKFLOW, SUBMISSION, tech-debt rewritten to match what shipped and was verified.
