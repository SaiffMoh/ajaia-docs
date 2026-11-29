# Tech debt and deliberate shortcuts

| # | Shortcut | Why | Fix later |
|---|---|---|---|
| 1 | Signup is invite-code only; no email verification or password reset | Internal tool; the deployment carries AI keys, so open signup would be an abuse vector | Email verification + reset, or SSO (OIDC) |
| 2 | No real-time co-editing (CRDT). Presence + "updated" bar + version check (409) instead | CRDT + websockets is days of work; conflicts are already safe | Yjs + Hocuspocus, live cursors |
| 3 | JWT in localStorage | Simplest for a SPA demo | httpOnly cookie session + CSRF protection |
| 4 | Rate limits (login, register, AI per-user and daily) are in memory, per process; `X-Forwarded-For` first hop is trusted | Single free instance behind Render's proxy | Redis-backed limits; trust only the platform proxy header |
| 5 | Uploads converted to documents, not stored as attachments | Free host has no persistent disk | Object storage (S3/R2) + attachments table |
| 6 | Role checked a moment before the conditional UPDATE: an editor revoked in the same millisecond can land one last write | Low impact; found by Opus review | Make the UPDATE itself conditional on owner/editor (EXISTS subquery) |
| 7 | Presence rows are never deleted, only ignored after 20 s; a removed member can linger in others' avatar list for up to 20 s | Cosmetic | Delete on leave + periodic cleanup |
| 8 | AI `text` isn't tied to the document's actual content (a reader can send any text, capped by limits) | Selection-based actions need client text | Server-side extraction for "summarize document"; per-user daily quota |
| 9 | Projects are flat (no nesting, no link sharing); project `updated_at` doesn't follow document edits | Timebox | Nested folders, activity timestamps |
| 10 | Editor bundle ~420 kB (Tiptap + extensions), lazy-loaded on the editor route | Acceptable for an internal tool | Split table/AI panels further |
