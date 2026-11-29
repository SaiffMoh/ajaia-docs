# 05 AI assist frontend (F2)

## Built
- `frontend/src/hooks/useAiStatus.ts`: GET /api/ai/status, cached in module scope (one fetch per session; failure caches `available:false`).
- `frontend/src/components/AiMenu.tsx`: sparkles "AI" button (aria-label "AI assist") with menu: Summarize document, Improve selection, Make shorter, Continue writing. Selection actions are aria-disabled with visible "Select some text first". Unavailable: button dimmed but focusable, menu shows "AI assist isn't available right now: <reason>" (also in `title`). Viewers see Summarize only.
- `frontend/src/components/AiResultPanel.tsx`: portal panel fixed under the sticky header (full width on mobile, max 640px). Shimmer loading, sanitized HTML result, Insert / Replace selection / Copy / Discard, "via provider · model" caption, Escape discards, inline errors by code (AI_NOT_CONFIGURED, AI_UNAVAILABLE + Retry, AI_RATE_LIMITED, AI_INPUT_TOO_LARGE, NETWORK_ERROR).
- Shared edits (additive): `lib/api.ts` (`aiStatus`, `aiAssist`, optional `signal` param on `request`), `lib/types.ts` (Ai* types), `EditorPage.tsx` (import + `<AiMenu>` before ExportMenu).

## Decisions
- Request sent with AbortController; aborted on Discard, new request and unmount. Editor is never locked.
- Text: selection (improve/shorter) else `editor.getText()`; truncated to 12000 chars (mirrors AI_MAX_INPUT_CHARS default) with a visible note; backend 413 also handled.
- Insert uses `insertContentAt` (summary at pos 0, else after the selection/cursor captured when the request started, clamped to doc size); Replace uses the captured range. Both go through editor transactions so autosave fires.
- Copy writes text/html + text/plain when ClipboardItem exists, else plain text.
- Result HTML rendered with dangerouslySetInnerHTML; relies on server nh3 sanitization (contract).
- Panel uses a small inline `<style>` for shimmer (avoids touching index.css); respects reduced motion.

## Verification
- `npx tsc --noEmit`: clean. `npx vite build --outDir ../.tmp-f2-dist --emptyOutDir`: OK (temp folder deleted).
- Not live-tested (dev server off-limits; backend in parallel).

## Gaps
- Captured insert range is not mapped if the user types while the request runs (clamped only).
- Escape while the menu is open and a panel is showing may close both.
- Max chars hardcoded (status endpoint does not expose it).
- Dark/mobile appearance unverified visually.
