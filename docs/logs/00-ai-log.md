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
