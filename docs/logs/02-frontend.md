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
