#!/usr/bin/env bash
# Deploy the current commit to a free Hugging Face Space (no card needed).
#
# Docker Spaces are paid, so this uses a free Python ("gradio" SDK) Space, which simply runs
# a Python entry file on port 7860. The entry file migrates the database and starts the same
# FastAPI app with uvicorn; the prebuilt SPA is served from ./static exactly like in Docker.
# Nothing in this repository changes: the Space gets a throwaway commit.
#
# Usage:  HF_USER=<username> HF_TOKEN=<write token> [HF_SPACE=ajaia-docs] scripts/deploy_hf.sh
# The token is only used in the push URL for this one command; it is not stored.
set -euo pipefail

DRY_RUN="${DRY_RUN:-}"   # set DRY_RUN=<dir> to assemble into <dir> without pushing
if [ -z "$DRY_RUN" ]; then : "${HF_USER:?set HF_USER}"; : "${HF_TOKEN:?set HF_TOKEN}"; fi
HF_USER="${HF_USER:-dry-run}"
HF_SPACE="${HF_SPACE:-ajaia-docs}"

root="$(git rev-parse --show-toplevel)"
sha="$(git -C "$root" rev-parse --short HEAD)"
if [ -n "$DRY_RUN" ]; then work="$DRY_RUN"; rm -rf "$work"; mkdir -p "$work"; else work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT; fi

echo "Building frontend…"
(cd "$root/frontend" && npm ci --silent && npm run build --silent)

echo "Assembling Space…"
git -C "$root" archive HEAD backend | tar -x -C "$work"
mv "$work/backend"/* "$work/backend"/.[!.]* "$work/" 2>/dev/null || true
rmdir "$work/backend"
rm -rf "$work/tests" "$work/.env" "$work/.venv" "$work/pyproject.toml" "$work/uv.lock" "$work/docker-entrypoint.sh" "$work/docker"
cp -r "$root/frontend/dist" "$work/static"

# Direct dependencies with ranges (not the exact lockfile pins): the Space installs gradio and
# its extras alongside, and exact pins (e.g. pydantic) conflict with them.
python "$root/scripts/hf_requirements.py" "$root/backend/pyproject.toml" > "$work/requirements.txt"

cat > "$work/space_main.py" <<'EOF'
"""Hugging Face Space entry point: migrate, then serve API + SPA on port 7860."""
import os
import subprocess
import sys

import uvicorn

os.environ.setdefault("STATIC_DIR", os.path.join(os.path.dirname(__file__), "static"))
subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
uvicorn.run("app.main:app", host="0.0.0.0", port=7860, proxy_headers=True, forwarded_allow_ips="*")
EOF

cat > "$work/README.md" <<EOF
---
title: Ajaia Docs
emoji: 📝
colorFrom: green
colorTo: gray
sdk: gradio
python_version: "3.12"
app_file: space_main.py
pinned: false
short_description: Lightweight collaborative document editor
---

Deployment build of [SaiffMoh/ajaia-docs](https://github.com/SaiffMoh/ajaia-docs) at commit \`${sha}\`.
Source, docs and tests live on GitHub.
EOF

if [ -n "$DRY_RUN" ]; then echo "Dry run: assembled in $work"; exit 0; fi
cd "$work"
git init -q -b main
git add -A
git -c user.name="deploy" -c user.email="deploy@localhost" commit -q -m "Deploy ${sha}"
git push -q --force "https://${HF_USER}:${HF_TOKEN}@huggingface.co/spaces/${HF_USER}/${HF_SPACE}" main
echo "Pushed ${sha}. Build logs: https://huggingface.co/spaces/${HF_USER}/${HF_SPACE}?logs=build"
echo "App URL: https://$(echo "${HF_USER}" | tr '[:upper:]_' '[:lower:]-')-${HF_SPACE}.hf.space"
