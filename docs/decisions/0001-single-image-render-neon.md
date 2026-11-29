# ADR-0001: One Docker image on Render (free) with Neon Postgres

**Status:** accepted · 2026-11-29

## Context
Reviewers need a live URL without anyone paying. The house stack is FastAPI + React + Postgres in Docker Compose.

## Decision
- Build one image: the Vite SPA is compiled in a Node stage and served by FastAPI next to `/api`. Same origin → no CORS config, one service to deploy.
- Host it on a Render free Docker web service (Blueprint in `render.yaml`).
- Use Neon's free Postgres instead of Render's (Render free Postgres expires after 30 days; Render free services have no persistent disk).
- Locally, `docker compose` runs the same image against `postgres:16-alpine`.

## Consequences
- Cold start: Render free sleeps after 15 idle minutes, so the first request can take ~1 minute. Documented in the README.
- No persistent disk → uploads are converted into documents, not stored as files (see ADR-0002 if attachments are added later: object storage such as S3/R2).
- Same image in every environment; only env vars change.
