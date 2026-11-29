# 08 – Main-session audit: phases 2, 3 and 3b

**Date:** 2026-11-29 · **Verdict:** accepted with debt (docs/tech-debt.md)

Scope: presence + live updates, version history, AI assist (OpenRouter → Groq), shared projects, formatting pack, invite-code signup + rate limits, editor header rework.

## Checks (run by the main session, not taken from agent reports)
| Check | Command / method | Result |
|---|---|---|
| Backend suite on a clean DB | `TEST_DATABASE_URL=…/ajaia_test_main uv run pytest -q` | **159 passed** |
| Migrations 0002 + 0003 | exercised by every test run (conftest runs `alembic upgrade head`); dev DB upgraded | OK |
| Frontend | `npx tsc --noEmit` + `vite build` | clean |
| E2E, real API + DB | `cd e2e && npx playwright test` | **8 passed**: core flow, two-browser presence/update/history restore, project inheritance, signup, 4 screenshot runs |
| Independent review | Opus `docs-reviewer` on the phase 2/3 diff | accept with 3 should-fixes → all fixed and re-tested |
| Live AI | one call per provider | OpenRouter (`openrouter/free`) via full API path OK; Groq (`openai/gpt-oss-20b`) OK |
| Visual | screenshots read: light/dark × desktop/mobile, history drawer, updated bar, project badges | header overflow found → reworked → re-checked |

## Findings and outcomes
| Severity | Finding | Outcome |
|---|---|---|
| should-fix | Sanitizer left a bare `<input>` (text field) when `type` was dropped: fake password box possible in version preview / AI panel | Fixed by main session: every input forced to a disabled checkbox; tests |
| should-fix | Project owner couldn't detach a removed member's document | Fixed (B1) + tests |
| should-fix | Snapshot HTML restored/previewed without re-sanitizing | Fixed (B1) + test with a legacy `<script>` snapshot |
| nit | Case-sensitive prompt delimiters; no global AI cap | Fixed (B2): regex escaping, `AI_DAILY_LIMIT` |
| nit | font-family kept raw value; merged-cell colwidth rejected | Fixed (main) |
| should-fix | Editor header overflowed at 1366px (Share wrapped, title truncated) | Reworked (F1): one row + "More actions" menu; verified in screenshots |
| info | First full e2e run: 2 failures were the new login rate limit (10/min/IP) doing its job | E2E stack runs the API with raised limits via env; prod keeps defaults. Documented in README |
| process | B1 hit the account's weekly model limit mid-task | Main session verified its saved work: all three fixes and their tests were present; suite green |

## Accepted debt
See docs/tech-debt.md (in-memory rate limits per process, presence rows not cleaned up, no real-time co-editing, JWT in localStorage, revoke-vs-write race).
