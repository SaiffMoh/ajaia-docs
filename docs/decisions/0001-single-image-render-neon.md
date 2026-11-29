# ADR-0001: One Docker image, free hosting, Neon Postgres

**Status:** accepted · 2026-11-29 (revised the same day after hosting constraints changed)

## Context
The brief requires a live URL and says reviewers must not have to pay for anything. The house stack is FastAPI + React + Postgres in Docker Compose.

## Decision
- **One image:** the Vite SPA is compiled in a Node stage and served by FastAPI next to `/api`, so there is one origin, no CORS and one service. Locally, `docker compose` runs the same image against `postgres:16-alpine`; CI builds it on every push.
- **Database:** Neon free Postgres (no expiry, no card). The app only sees `DATABASE_URL`.
- **Hosting:** the plan was Render's free web service. What happened on deploy day:

| Host | Outcome |
|---|---|
| Render (Blueprint, then manual web service) | Asked for a credit card |
| Hugging Face Docker Space | Docker SDK is now paid |
| Hugging Face Python ("gradio") Space running uvicorn | Free CPU now needs PRO; a new Space defaulted to ZeroGPU, which expects GPU functions. Faking one would misuse a GPU tier meant for ML demos, so rejected |
| **Back4app Containers** | **No card. Builds this repo's Dockerfile unchanged. Live.** |
| Vercel (static SPA + FastAPI as a serverless function) | No card, never sleeps. Needs small serverless adjustments: `NullPool` when `VERCEL` is set (fresh event loop per invocation), import cap 4 MB (Vercel's 4.5 MB body limit), migrations run outside cold start. **Primary live URL** |

- A scheduled GitHub Action pings `/api/health` every 10 minutes so the free container doesn't sleep while reviewers test.

## Consequences
- The same code runs in all environments; only env vars change. `APP_ENV=prod` refuses to start without a strong `JWT_SECRET`. That check caught a missing variable on the first Vercel deploy; a second failure was a truncated `DATABASE_URL` (an `…` pasted from the dashboard), found in the runtime logs and fixed via the Vercel API.
- Uploads are converted into documents, not stored as files (no persistent disk on free hosts). Attachments would need object storage (S3/R2).
- In-memory rate limits are per process / per function instance (tech debt #4).
- Lesson: free tiers change. Keeping the app a plain container plus a `DATABASE_URL` made switching hosts a configuration task, not a code change.
