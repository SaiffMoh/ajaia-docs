# Tech debt and deliberate shortcuts

| # | Shortcut | Why | Fix later |
|---|---|---|---|
| 1 | Seeded users, no signup / password reset | Timebox; brief allows simulated users | Real auth (OIDC / magic link) |
| 2 | No real-time co-editing; conflicts resolved with version check (409) | CRDT + websockets is days of work | Yjs + Hocuspocus/y-websocket, presence |
| 3 | JWT in localStorage | Simplest for a SPA demo | httpOnly cookie session + CSRF |
| 4 | No rate limiting on login | Timebox | Rate limit per IP + email (Redis) |
| 6 | Role checked before the conditional UPDATE: an editor revoked in the same millisecond can land one last write | Low impact; found by Opus review | Make the UPDATE itself conditional on owner/editor (EXISTS subquery) |
| 5 | Uploads converted to documents, not stored as attachments | Free host has no persistent disk | Object storage (S3/R2) + attachments table |
