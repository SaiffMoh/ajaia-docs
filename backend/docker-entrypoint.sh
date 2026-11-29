#!/bin/sh
# Run migrations (retrying until the database accepts connections), then start the API.
set -e

attempt=1
until alembic upgrade head; do
  if [ "$attempt" -ge 30 ]; then
    echo "Database not reachable after $attempt attempts, giving up." >&2
    exit 1
  fi
  echo "Migration attempt $attempt failed; retrying in 2s..." >&2
  attempt=$((attempt + 1))
  sleep 2
done

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8200}" --proxy-headers --forwarded-allow-ips='*'
