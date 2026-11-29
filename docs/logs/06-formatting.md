# 06 Formatting pack (F2, P3-B)

## Built
- `frontend/src/lib/editorExtensions.ts`: StarterKit (Link configured: openOnClick false, autolink, http/https/mailto), Placeholder, TextStyleKit (font family + size only), TextAlign, Highlight, TaskList/TaskItem (nested), TableKit, CharacterCount. Exports the fixed `FONT_FAMILIES` / `FONT_SIZES` lists.
- `Toolbar.tsx`: existing buttons untouched; added Align (4), Highlight, Checklist, Quote, Code block, Divider, Font and Size selects, Link popover (set/edit/remove, rejects non-http/mailto schemes), Table menu (insert 3x3, add/delete row/col, delete table; row/col items aria-disabled outside a table). Popovers are portaled (`components/toolbar/FloatingPanel.tsx`) so the horizontally scrolling toolbar does not clip them.
- `EditorFooter.tsx`: "N words · M characters" under the page.
- `index.css`: mark (readable in dark), task list, tables (header bg, selected cell). `index.html`: JetBrains Mono + Caveat added to the Google Fonts link.
- `lib/format.ts` htmlToMarkdown: GFM tables, `- [ ]`/`- [x]` tasks (existing code/hr handling kept).
- New deps: `@tiptap/extension-{text-style,text-align,highlight,table}@^3.35.1`.

## Verification
`npx tsc --noEmit` clean; `vite build` to a temp dir OK (deleted). Not live-tested (no dev server).

## Gaps
- Font/size values are restricted by the toolbar only; pasted or loaded HTML is not re-validated client-side (server sanitizer is the gate).
- No keyboard shortcuts were added for align/highlight/etc.; titles list shortcuts only where Tiptap defines them (some titles may be aspirational: verify live).
- Table column resizing disabled.
- Link popover is toolbar-only (no hover bubble).

## Signup UI
- `pages/SignupPage.tsx` (Name, Email, Password with show/hide + hint, Invite code, "Create account"); `/signup` route in main.tsx; `register` added to AuthProvider (stores session like login); `api.authConfig/register`; friendlyError maps INVALID_INVITE_CODE, SIGNUP_DISABLED, WEAK_PASSWORD, EMAIL_TAKEN, VALIDATION_ERROR, RATE_LIMITED (retry seconds, also shown on login).
- LoginPage fetches /auth/config and shows "Have an invite code? Create an account" only if signup_enabled.
- Verified: tsc clean, temp-dir vite build OK. Not live-tested.
