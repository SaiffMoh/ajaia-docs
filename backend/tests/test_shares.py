from tests.conftest import Q3, WELCOME, doc_id_by_title


async def test_owner_lists_shares(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    shares = (await client.get(f"/api/documents/{doc_id}/shares", headers=alice)).json()
    assert [(s["user"]["email"], s["role"]) for s in shares] == [("bob@ajaia.test", "editor")]


async def test_share_upserts_role_by_email(client, alice, carol):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": " CAROL@ajaia.test ", "role": "viewer"}, headers=alice)
    assert res.status_code == 201 and res.json()["role"] == "viewer"
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": "carol@ajaia.test", "role": "editor"}, headers=alice)
    assert res.json()["role"] == "editor"
    shares = (await client.get(f"/api/documents/{doc_id}/shares", headers=alice)).json()
    assert len(shares) == 2
    assert (await client.get(f"/api/documents/{doc_id}", headers=carol)).json()["my_role"] == "editor"


async def test_only_owner_can_manage_shares(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)  # bob is editor
    assert (await client.get(f"/api/documents/{doc_id}/shares", headers=bob)).status_code == 403
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": "carol@ajaia.test", "role": "viewer"}, headers=bob)
    assert res.status_code == 403
    assert (await client.delete(f"/api/documents/{doc_id}/shares/1", headers=bob)).status_code == 403


async def test_stranger_gets_404_on_shares(client, alice, carol):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    assert (await client.get(f"/api/documents/{doc_id}/shares", headers=carol)).status_code == 404


async def test_share_with_unknown_email_or_self_fails(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": "nobody@ajaia.test", "role": "viewer"}, headers=alice)
    assert res.status_code == 404 and res.json()["error"]["code"] == "USER_NOT_FOUND"
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": "alice@ajaia.test", "role": "viewer"}, headers=alice)
    assert res.status_code == 422 and res.json()["error"]["code"] == "CANNOT_SHARE_WITH_SELF"


async def test_invalid_role_is_rejected(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": "carol@ajaia.test", "role": "owner"}, headers=alice)
    assert res.status_code == 422


async def test_revoke_removes_access(client, alice, carol):
    doc_id = await doc_id_by_title(client, carol, Q3)
    carol_id = (await client.get("/api/auth/me", headers=carol)).json()["id"]
    assert (await client.delete(f"/api/documents/{doc_id}/shares/{carol_id}", headers=alice)).status_code == 204
    assert (await client.get(f"/api/documents/{doc_id}", headers=carol)).status_code == 404
    shared_titles = {d["title"] for d in (await client.get("/api/documents", headers=carol)).json()["shared"]}
    assert Q3 not in shared_titles
    assert (await client.delete(f"/api/documents/{doc_id}/shares/{carol_id}", headers=alice)).status_code == 404


async def test_editor_cannot_add_or_revoke_shares(client, alice, bob):
    doc_id = await doc_id_by_title(client, bob, WELCOME)
    bob_id = (await client.get("/api/auth/me", headers=bob)).json()["id"]
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": "carol@ajaia.test", "role": "editor"}, headers=bob)
    assert res.status_code == 403 and res.json()["error"]["code"] == "FORBIDDEN"
    assert (await client.delete(f"/api/documents/{doc_id}/shares/{bob_id}", headers=bob)).status_code == 403
