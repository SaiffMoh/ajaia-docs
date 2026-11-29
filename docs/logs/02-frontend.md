# 02 – Frontend

## Built
Vite + React 19 + TS strict + Tailwind v4 + react-router + Tiptap v3 (`frontend/`).
- `src/lib/`: `api.ts` (single typed client, bearer injection, `ApiError{status,code,message,details}`, global 401 → clear session + `/login`, `friendlyError(code)`), `types.ts`, `auth.tsx`, `format.ts` (relative time, download, tiny HTML→Markdown).
- `pages/`: `LoginPage` (demo quick-fill, inline INVALID_CREDENTIALS), `DocumentsPage` (My documents / Shared with me, role badge + owner, New, Import, delete w/ confirm, loading/error/empty), `EditorPage`.
- `components/`: `Toolbar`, `SaveStatus`, `ShareDialog`, `ImportButton`, `ExportMenu` (HTML + Markdown, client-side), `RoleBadge`, `AppHeader`.

## Decisions
- Autosave: refs hold version/latest html/dirty flags; 1000 ms debounce; a single in-flight PATCH, edits made mid-flight trigger one follow-up PATCH with the newest content and the newest version. Title saves on blur/Enter through the same queue.
- 409 VERSION_CONFLICT: banner "This document was changed by someone else." with Load latest (setContent from `details.current`, no re-save) / Keep mine (re-PATCH with `current.version`). Autosave is paused while a conflict is unresolved.
- Failed save keeps dirty flag, status "Offline / error – retry". `beforeunload` warns unless status is Saved; unmount flushes best-effort.
- Viewer: `editable:false`, toolbar hidden, read-only title, "View only" badge. Non-owner sees "Shared by <owner>"; only owner sees Share.
- Design: calm, document-first. Serif (Source Serif 4, Georgia fallback) for the paper, Inter for UI, deep teal accent on a warm-grey canvas. Motion per emil-design-eng: 140 ms press scale, 160 ms origin-aware menu pop, 200 ms dialog/banner ease-out, `prefers-reduced-motion` falls back to fades. Fonts come from Google Fonts with system fallbacks.
- ids are typed as `number` (PLAN does not specify; change `types.ts` if backend uses UUIDs).

## Verification
- `npm run build` (tsc --noEmit + vite build): passes, 0 TS errors. `npx tsc --noEmit`: clean. Only warning: chunk >500 kB (Tiptap).
- **Backend was NOT running on :8200** (`curl` refused; `backend/` was still being built), so no live end-to-end test against the real API was possible.
- Instead, a Playwright (chromium) smoke ran against `vite dev` with **all `/api` calls mocked in the test** (in-memory fake following PLAN contract). Result: demo quick-fill + login, documents list (owned + shared/viewer badge), open doc, Ctrl+B typed text produced a PATCH containing `<strong>bold typed</strong>` and status returned to Saved, Bold button `aria-pressed=true`, ShareDialog renders shares + picker, forced 409 shows the banner and "Keep mine" re-PATCHed with the bumped version. Desktop 1366 and mobile 390. This proves frontend logic against the contract only; real integration still needs to be run by the main session.
- Screenshots in `docs/screenshots/`: `02-frontend-login-{desktop,mobile}.png`, `02-frontend-documents-{desktop,mobile}.png`, `02-frontend-editor-{desktop,mobile}.png`, `02-frontend-share-desktop.png`, `02-frontend-conflict-desktop.png` (all from the mocked run).
- Dev server stopped after tests.

## Gaps
- Not live-tested: import errors, delete, viewer mode, share add/remove against the real backend (code written to contract; viewer mode and import not exercised even in the mock).
- Mobile toolbar scrolls horizontally (list buttons are off-screen initially); no scroll hint.
- No code-splitting; no component tests; a11y pass left to the main session. Share dialog has no focus trap.
- Role change in ShareDialog reuses POST upsert (per contract).

## Round 2 - polish + dark mode
- Tokens: CSS variables (canvas, paper, ink, muted, line, hover, accent/-ink/-soft/-text, danger, warning) in `src/index.css`, mapped into Tailwind via `@theme inline`. Light default; dark follows `prefers-color-scheme` unless `data-theme` is set. `ThemeToggle` (aria-label "Toggle theme", sun/moon) persists to `localStorage["ajaia.theme"]`; an inline script in `index.html` applies it before first paint. Dark: #121211 canvas, #1b1b1a paper, #e8e6e1 ink, #a09d96 muted (both above 4.5:1 by calculation; not measured with a tool).
- Editor: removed the heavy focus border on the paper (only a faint shadow shift); lucide-react icons in 32px square toolbar buttons with thin dividers, sticky with the header, horizontal scroll with fade edge under 640px. Prose colours themed.
- Documents: hover-revealed Delete (also visible on keyboard focus and coarse pointers), file icon, owner avatar on shared rows, distinct Editor (teal) / Viewer (amber) badges; header has user avatar and theme toggle.
- ShareDialog: focus trap, Esc closes, focus returns to the Share button.
- `EditorPage` is lazy-loaded; main chunk 280 kB, editor chunk 420 kB.
- All accessible names from round 1 kept unchanged.
- Verification: `npm run build` clean. Backend was NOT up on :8200, so screenshots are from the mocked-API run (`docs/screenshots/03-polish-mocked-{light,dark}-*.png`, desktop + mobile), not real ones. Focus trap and avatar/badge behaviour were not driven in a browser test.

## Round 3 - presence + version history (F1)
- New: `src/hooks/usePresence.ts` (5 s heartbeat while the tab is visible, state "editing" if dirty or typed in last 10 s, DELETE on unmount/pagehide, all errors swallowed), `components/PresenceAvatars.tsx` (max 3 + "+N", aria-label/title "Bob is editing"), `components/UpdatedBar.tsx` ("<name> updated this document" + "Load changes"; only shown when remote version > local, status is Saved and no conflict), `components/HistoryDrawer.tsx` (right drawer, full width under 640px; list with relative time, author and "Current" tag; read-only preview; "Restore this version" for owner/editor; Esc closes, focus trap, focus returns to the History button).
- Additive edits: `lib/types.ts` (presence/version types), `lib/api.ts` (heartbeat, leavePresence, listVersions, getVersion, restoreVersion), `pages/EditorPage.tsx` (localVersion state, `applyDoc`, header History button aria-label "Version history", mounts), `index.css` (drawer animation).
- Restore 409 reuses the existing conflict banner (Load latest / Keep mine).
- Verification: `npx tsc --noEmit` clean; `vite build` to a temp dir passes (dir removed). Not run in a browser or against the backend (told not to run vite); live testing left to the main session.
- Gaps: presence/versions endpoints are coded to the PLAN contract only; restoring with unsaved local edits discards them (no prompt).

## Round 4 - shared projects UI (F1)
- New: `pages/ProjectPage.tsx` (`/projects/:id`: inline rename for owner, member avatars + "Members" dialog, project documents, New document / Import file only for owner/editor and sent with project_id, owner-only Delete project with confirm, friendly not-found), `components/Sidebar.tsx` (All documents + Projects with role dot + inline "New project"; becomes a select under 768px), `components/ProjectMembersDialog.tsx` (ShareDialog-style, focus trap, read-only for non-owners), `components/MoveToProject.tsx` (owner-only select, aria-label "Move to project"), `components/DocList.tsx` (Row/Section moved out of DocumentsPage; shared rows show "Editor · via project X" / "Viewer · shared directly").
- Edited: `DocumentsPage.tsx` (sidebar layout, region names unchanged), `ImportButton` (optional projectId), `lib/api.ts` + `lib/types.ts` (project endpoints/types, `project_id` on create/import, `access_via`/`project` on docs), `main.tsx` route, `EditorPage.tsx` (breadcrumb link + MoveToProject, small additive).
- Verification: `npx tsc --noEmit` clean, temp-dir vite build passes. Not run in a browser or against the backend (no dev server allowed); main session live-tests.
- Gaps: after Move to project the local version is only synced when there are no unsaved edits; sidebar project list refreshes on navigation, not on member changes.

## Round 5 - editor chrome
- Header now one row at >=640px (container 1280px): left = back, project breadcrumb, title (flex-1, min 240px); right = presence, save status, History, AI, Share (primary), More. `MoreMenu` (aria-label "More actions", MoreHorizontal) holds the owner-only Project select (`Move to project`, PUT unchanged), "Download as HTML", "Download as Markdown" and "Toggle theme". `ExportMenu` deleted. 390px: row 1 = back, title, Share, More; row 2 = view-only badge, presence, save status, History, AI.
- Toolbar kept as buttons (all aria-labels unchanged), widened to the same 1280px container so it should fit one line at 1366; below 1280px it scrolls horizontally with the fade hint (breakpoint moved from 640 to 1280 in index.css). Title input truncates long titles; breadcrumb project name truncates with a title tooltip; presence keeps max 3 + "+N".
- Verified: tsc clean, temp-dir vite build passes. Not screenshot-tested (no dev server); toolbar single-line fit at 1366 and the 200-char/8-peer/empty-doc cases are by construction only.
