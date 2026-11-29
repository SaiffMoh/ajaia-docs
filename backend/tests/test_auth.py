async def test_login_returns_token_and_user(client):
    res = await client.post("/api/auth/login", json={"email": "Alice@Ajaia.test", "password": "Password123!"})
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "alice@ajaia.test"


async def test_login_with_wrong_password_is_rejected(client):
    res = await client.post("/api/auth/login", json={"email": "alice@ajaia.test", "password": "nope"})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "INVALID_CREDENTIALS"


async def test_missing_or_bad_token_is_unauthorized(client):
    assert (await client.get("/api/auth/me")).json()["error"]["code"] == "UNAUTHORIZED"
    res = await client.get("/api/documents", headers={"Authorization": "Bearer garbage"})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "UNAUTHORIZED"


async def test_me_and_users_exclude_caller(client, alice):
    assert (await client.get("/api/auth/me", headers=alice)).json()["email"] == "alice@ajaia.test"
    emails = {u["email"] for u in (await client.get("/api/users", headers=alice)).json()}
    assert emails == {"bob@ajaia.test", "carol@ajaia.test"}


async def test_validation_errors_use_envelope(client):
    res = await client.post("/api/auth/login", json={"email": "a@b.c", "password": "x", "extra": 1})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_health(client):
    assert (await client.get("/api/health")).json() == {"status": "ok"}


async def test_unknown_email_gets_same_error_as_wrong_password(client):
    res = await client.post("/api/auth/login", json={"email": "ghost@ajaia.test", "password": "Password123!"})
    assert res.status_code == 401 and res.json()["error"]["code"] == "INVALID_CREDENTIALS"
