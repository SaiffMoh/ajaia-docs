# 03 – Main-session audit: backend + frontend integration

**Date:** 2026-11-29 · **Verdict:** accepted with debt (see docs/tech-debt.md #6)

## What was checked
| Check | Command / method | Result |
|---|---|---|
| Backend suite (re-run by main session, not trusted from agent) | `cd backend && uv run pytest -q` | 46 passed |
| Migration exercised by tests | conftest runs `alembic upgrade head` | yes |
| Independent review | Opus `docs-reviewer` + security-and-hardening skill | 5 should-fix + 6 nits; all fixed except #7 (logged as debt) |
| Frontend type-check + build | `npm run build` (tsc --noEmit + vite build) | clean; editor lazy-loaded |
| **Real end-to-end** (no mocks) | `cd e2e && npx playwright test` against API :8200 + Vite :5280 | **1 passed (10.7s)** |
| Visual check | screenshots read by main session | light + dark OK, roles visible |

## E2E journey covered
Alice creates a doc → H1, bold, bullet list → renames → autosave "Saved" → reload keeps title + formatting → shares with Bob (editor) and Carol (viewer) → Bob sees it only under "Shared with me", edits and saves → Carol sees Bob's edit, read-only (contenteditable=false, no toolbar, no Share) → Carol imports `notes.md` → new doc with H1, bullets, numbered list.

## Findings
| Severity | Finding | Action |
|---|---|---|
| should-fix | Frontend agent verified only against a mocked API | Main session wrote and ran the real-API e2e; mocked screenshots deleted so none are presented as real |
| nit | My e2e selector `getByLabel("Password")` matched the demo-accounts region too | Switched to role-based selector |
| nit | Vite refused to start while the agent's dev server held the command lock | Waited for agent to stop it; documented "stop servers you start" |
