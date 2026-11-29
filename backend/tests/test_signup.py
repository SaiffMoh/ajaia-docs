import pytest

from app.core import ratelimit
from app.core.config import Settings
from app.services import auth as auth_service

CODE = "test-invite-code"
GOOD = {"name": "  Dana   Reviewer ", "email": " Dana@Example.COM ", "password": "longpass123", "invite_code": CODE}


@pytest.fixture(autouse=True)
def reset_limits():
    ratelimit.reset()
    yield
    ratelimit.reset()


@pytest.fixture
def use_settings(monkeypatch):
    def apply(**overrides):
        values = dict(invite_code=CODE, login_rate_limit_per_minute=1000, register_rate_limit_per_10_minutes=1000)
        values.update(overrides)
        s = Settings(**values)
        monkeypatch.setattr(auth_service, "get_settings", lambda: s)
        return s

    return apply


async def _register(client, **changes):
    return await client.post("/api/auth/register", json={**GOOD, **changes})


@pytest.mark.parametrize("code", [None, "", "   "])
async def test_signup_disabled(client, use_settings, code):
    use_settings(invite_code=code)
    assert (await client.get("/api/auth/config")).json() == {"signup_enabled": False}
    res = await _register(client)
    assert res.status_code == 403 and res.json()["error"]["code"] == "SIGNUP_DISABLED"


async def test_config_enabled_is_public(client, use_settings):
    use_settings()
    res = await client.get("/api/auth/config")
    assert res.status_code == 200 and res.json() == {"signup_enabled": True}


async def test_wrong_invite_code(client, use_settings):
    use_settings()
    for code in ("wrong", CODE + "x", CODE.upper()):
        res = await _register(client, invite_code=code)
        assert res.status_code == 403 and res.json()["error"]["code"] == "INVALID_INVITE_CODE"
    assert CODE not in res.text


@pytest.mark.parametrize("password", ["short1", "onlyletterslong", "1234567890123", "a1" + "x" * 80])
async def test_weak_password(client, use_settings, password):
    use_settings()
    res = await _register(client, password=password)
    assert res.status_code == 422 and res.json()["error"]["code"] == "WEAK_PASSWORD"


async def test_duplicate_email_case_insensitive(client, use_settings):
    use_settings()
    assert (await _register(client)).status_code == 201
    res = await _register(client, email="DANA@example.com")
    assert res.status_code == 409 and res.json()["error"]["code"] == "EMAIL_TAKEN"
    res = await _register(client, email="Alice@Ajaia.test")  # seeded account
    assert res.status_code == 409


async def test_success_then_login_and_visible_to_others(client, alice, use_settings):
    use_settings()
    res = await _register(client)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["token_type"] == "bearer" and body["access_token"]
    assert body["user"]["email"] == "dana@example.com" and body["user"]["name"] == "Dana Reviewer"
    assert "password" not in res.text and "hash" not in res.text

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.json()["email"] == "dana@example.com"
    login = await client.post("/api/auth/login", json={"email": "DANA@example.com", "password": "longpass123"})
    assert login.status_code == 200 and login.json()["user"]["id"] == body["user"]["id"]
    others = (await client.get("/api/users", headers=alice)).json()
    assert "dana@example.com" in [u["email"] for u in others]


@pytest.mark.parametrize(
    "changes",
    [{"name": "   "}, {"name": "x" * 81}, {"email": "not-an-email"}, {"email": "a@b"}, {"extra": 1}],
)
async def test_register_validation(client, use_settings, changes):
    use_settings()
    res = await _register(client, **changes)
    assert res.status_code == 422 and res.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_register_rate_limit_per_ip(client, use_settings):
    use_settings(register_rate_limit_per_10_minutes=5)
    for _ in range(5):  # wrong codes count too, so the code cannot be brute-forced
        assert (await _register(client, invite_code="nope")).status_code == 403
    res = await _register(client)
    assert res.status_code == 429
    err = res.json()["error"]
    assert err["code"] == "RATE_LIMITED" and 0 < err["details"]["retry_after_seconds"] <= 600
    # A different first X-Forwarded-For hop is a different client.
    res = await client.post("/api/auth/register", json=GOOD, headers={"X-Forwarded-For": "203.0.113.9, 10.0.0.1"})
    assert res.status_code == 201


async def test_login_rate_limit_per_ip(client, use_settings):
    use_settings(login_rate_limit_per_minute=10)
    for _ in range(10):
        res = await client.post("/api/auth/login", json={"email": "alice@ajaia.test", "password": "wrong"})
        assert res.status_code == 401
    res = await client.post("/api/auth/login", json={"email": "alice@ajaia.test", "password": "Password123!"})
    assert res.status_code == 429 and res.json()["error"]["code"] == "RATE_LIMITED"
    assert 0 < res.json()["error"]["details"]["retry_after_seconds"] <= 60
    other = await client.post(
        "/api/auth/login",
        json={"email": "alice@ajaia.test", "password": "Password123!"},
        headers={"X-Forwarded-For": "198.51.100.7"},
    )
    assert other.status_code == 200
