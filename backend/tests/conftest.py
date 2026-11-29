import os
import subprocess
import sys
from pathlib import Path

# Point the app at the test database before anything imports app.database.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://ajaia:ajaia@localhost:5462/ajaia_test"
)
os.environ["SEED_DEMO"] = "false"
os.environ.setdefault("JWT_SECRET", "test-secret-that-is-at-least-32-bytes-long")
# Every fixture logs in from the same test IP; real limits are exercised in test_signup.py.
os.environ["LOGIN_RATE_LIMIT_PER_MINUTE"] = "1000000"
os.environ["REGISTER_RATE_LIMIT_PER_10_MINUTES"] = "1000000"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app import models  # noqa: E402,F401
from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed import DEMO_PASSWORD, seed_demo  # noqa: E402


BACKEND_DIR = Path(__file__).resolve().parents[1]


def run_alembic(*args: str) -> None:
    """Run Alembic in a subprocess (its env.py owns its own event loop)."""
    subprocess.run([sys.executable, "-m", "alembic", *args], cwd=BACKEND_DIR, env=os.environ.copy(), check=True)


@pytest.fixture(scope="session", autouse=True)
async def schema():
    # Build the schema from the real migration so it is exercised on every run.
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await engine.dispose()
    run_alembic("upgrade", "head")
    yield
    await engine.dispose()


@pytest.fixture(autouse=True)
async def seeded(schema):
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE document_shares, documents, users RESTART IDENTITY CASCADE"))
    async with SessionLocal() as session:
        await seed_demo(session)
    yield


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def _login(client: AsyncClient, email: str) -> dict:
    res = await client.post("/api/auth/login", json={"email": email, "password": DEMO_PASSWORD})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
async def alice(client):
    return await _login(client, "alice@ajaia.test")


@pytest.fixture
async def bob(client):
    return await _login(client, "bob@ajaia.test")


@pytest.fixture
async def carol(client):
    return await _login(client, "carol@ajaia.test")


async def doc_id_by_title(client: AsyncClient, headers: dict, title: str) -> int:
    res = await client.get("/api/documents", headers=headers)
    docs = res.json()["owned"] + res.json()["shared"]
    return next(d["id"] for d in docs if d["title"] == title)


WELCOME = "Welcome to Ajaia Docs"  # alice owns, bob = editor
Q3 = "Q3 Planning notes"  # alice owns, carol = viewer
