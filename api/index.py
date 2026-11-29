"""Vercel serverless entry point: exposes the FastAPI app from backend/ as an ASGI function.

The SPA is served by Vercel's CDN (frontend/dist); vercel.json rewrites /api/* here.
Migrations run from the repo/CI against Neon, not at cold start.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.main import app  # noqa: E402,F401
