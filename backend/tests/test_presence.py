from sqlalchemy import text

from app.database import engine
from tests.conftest import Q3, WELCOME, doc_id_by_title


async def _beat(client, headers, doc_id, state="viewing"):
    return await client.post(f"/api/documents/{doc_id}/presence", json={"state": state}, headers=headers)


async def test_presence_lists_others_but_not_self(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    assert (await _beat(client, alice, doc_id)).json()["others"] == []

    res = await _beat(client, bob, doc_id, "editing")
    assert res.status_code == 200
    others = res.json()["others"]
    assert [(o["user"]["email"], o["state"]) for o in others] == [("alice@ajaia.test", "viewing")]

    others = (await _beat(client, alice, doc_id)).json()["others"]
    assert [(o["user"]["email"], o["state"]) for o in others] == [("bob@ajaia.test", "editing")]


async def test_presence_expires_after_20_seconds(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    await _beat(client, bob, doc_id)
    async with engine.begin() as conn:
        await conn.execute(text("UPDATE document_presence SET last_seen = now() - interval '21 seconds'"))
    assert (await _beat(client, alice, doc_id)).json()["others"] == []


async def test_presence_reports_latest_version_and_editor(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    await _beat(client, alice, doc_id)  # alice's session has the doc loaded at v1
    await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": "<p>bob</p>"}, headers=bob)
    body = (await _beat(client, alice, doc_id)).json()
    assert body["version"] == 2
    assert body["updated_by"]["email"] == "bob@ajaia.test"


async def test_leaving_removes_presence(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    await _beat(client, bob, doc_id)
    assert (await client.delete(f"/api/documents/{doc_id}/presence", headers=bob)).status_code == 204
    assert (await _beat(client, alice, doc_id)).json()["others"] == []


async def test_viewer_can_heartbeat(client, carol):
    doc_id = await doc_id_by_title(client, carol, Q3)
    assert (await _beat(client, carol, doc_id)).status_code == 200


async def test_stranger_presence_is_404(client, alice, carol):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    res = await _beat(client, carol, doc_id)
    assert res.status_code == 404 and res.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"
    assert (await client.delete(f"/api/documents/{doc_id}/presence", headers=carol)).status_code == 404


async def test_invalid_presence_state_is_422(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    assert (await _beat(client, alice, doc_id, "typing")).status_code == 422
