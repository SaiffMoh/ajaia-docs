from sqlalchemy import text

from app.database import engine
from tests.conftest import Q3, WELCOME, doc_id_by_title


async def _versions(client, headers, doc_id):
    res = await client.get(f"/api/documents/{doc_id}/versions", headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


async def _patch(client, headers, doc_id, version, html):
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": version, "content_html": html}, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


async def _age_snapshots(minutes: int = 3) -> None:
    async with engine.begin() as conn:
        await conn.execute(text(f"UPDATE document_versions SET created_at = created_at - interval '{minutes} minutes'"))


async def test_create_and_import_record_a_snapshot(client, alice):
    doc = (await client.post("/api/documents", json={"title": "Fresh"}, headers=alice)).json()
    [snap] = await _versions(client, alice, doc["id"])
    assert snap["version"] == 1 and snap["title"] == "Fresh" and snap["created_by"]["email"] == "alice@ajaia.test"

    imported = (await client.post("/api/documents/import", files={"file": ("a.md", b"# A")}, headers=alice)).json()
    assert len(await _versions(client, alice, imported["id"])) == 1


async def test_same_user_saves_within_2_minutes_coalesce(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)  # seed snapshot by alice
    await _patch(client, alice, doc_id, 1, "<p>one</p>")
    await _patch(client, alice, doc_id, 2, "<p>two</p>")
    [snap] = await _versions(client, alice, doc_id)
    assert snap["version"] == 3
    detail = (await client.get(f"/api/documents/{doc_id}/versions/{snap['id']}", headers=alice)).json()
    assert detail["content_html"] == "<p>two</p>"


async def test_different_user_or_old_snapshot_inserts_new_one(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    await _patch(client, bob, doc_id, 1, "<p>bob</p>")  # different user -> insert
    assert len(await _versions(client, alice, doc_id)) == 2

    await _age_snapshots()
    await _patch(client, bob, doc_id, 2, "<p>bob later</p>")  # same user but > 2 min -> insert
    versions = await _versions(client, alice, doc_id)
    assert len(versions) == 3


async def test_versions_listed_newest_first(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    await _patch(client, bob, doc_id, 1, "<p>bob</p>")
    await _patch(client, alice, doc_id, 2, "<p>alice</p>")
    versions = await _versions(client, alice, doc_id)
    assert [v["version"] for v in versions] == [3, 2, 1]
    assert [v["created_by"]["email"] for v in versions] == ["alice@ajaia.test", "bob@ajaia.test", "alice@ajaia.test"]
    assert "content_html" not in versions[0]


async def test_viewer_can_list_but_not_restore(client, alice, carol):
    doc_id = await doc_id_by_title(client, carol, Q3)
    [snap] = await _versions(client, carol, doc_id)
    res = await client.post(f"/api/documents/{doc_id}/versions/{snap['id']}/restore", json={"version": 1}, headers=carol)
    assert res.status_code == 403 and res.json()["error"]["code"] == "FORBIDDEN"


async def test_stranger_cannot_see_versions(client, alice, carol):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    assert (await client.get(f"/api/documents/{doc_id}/versions", headers=carol)).status_code == 404


async def test_restore_bumps_version_and_records_new_snapshot(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    original = (await _versions(client, alice, doc_id))[0]
    await _patch(client, bob, doc_id, 1, "<p>vandalised</p>")

    res = await client.post(f"/api/documents/{doc_id}/versions/{original['id']}/restore", json={"version": 2}, headers=bob)
    assert res.status_code == 200
    doc = res.json()
    assert doc["version"] == 3 and doc["my_role"] == "editor"
    assert "Welcome to Ajaia Docs" in doc["content_html"]

    versions = await _versions(client, alice, doc_id)
    # restore is never coalesced into bob's previous snapshot, so the vandalised state stays restorable
    assert [v["version"] for v in versions] == [3, 2, 1]


async def test_restore_with_stale_version_is_409(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    original = (await _versions(client, alice, doc_id))[0]
    await _patch(client, bob, doc_id, 1, "<p>bob</p>")
    res = await client.post(f"/api/documents/{doc_id}/versions/{original['id']}/restore", json={"version": 1}, headers=alice)
    assert res.status_code == 409
    assert res.json()["error"]["details"]["current"]["version"] == 2


async def test_foreign_or_unknown_version_is_404(client, alice):
    welcome = await doc_id_by_title(client, alice, WELCOME)
    q3 = await doc_id_by_title(client, alice, Q3)
    q3_snap = (await _versions(client, alice, q3))[0]
    for path in (f"/api/documents/{welcome}/versions/{q3_snap['id']}", f"/api/documents/{welcome}/versions/99999"):
        res = await client.get(path, headers=alice)
        assert res.status_code == 404 and res.json()["error"]["code"] == "VERSION_NOT_FOUND"
    res = await client.post(f"/api/documents/{welcome}/versions/{q3_snap['id']}/restore", json={"version": 1}, headers=alice)
    assert res.status_code == 404 and res.json()["error"]["code"] == "VERSION_NOT_FOUND"


async def test_history_is_capped_at_50(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    version = 1
    for i in range(55):  # alternate users so every save inserts
        doc = await _patch(client, alice if i % 2 else bob, doc_id, version, f"<p>{i}</p>")
        version = doc["version"]
    versions = await _versions(client, alice, doc_id)
    assert len(versions) == 50
    assert versions[0]["version"] == version
    assert versions[-1]["version"] == version - 49


async def test_legacy_snapshot_html_is_resanitized_on_read_and_restore(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    async with engine.begin() as conn:
        vid = (
            await conn.execute(
                text(
                    "INSERT INTO document_versions (document_id, version, title, content_html, created_by_id, created_at) "
                    "VALUES (:d, 1, 'Legacy', '<p>ok</p><script>alert(1)</script><img src=x onerror=alert(2)>', NULL, "
                    "now() - interval '1 day') RETURNING id"
                ),
                {"d": doc_id},
            )
        ).scalar_one()

    detail = (await client.get(f"/api/documents/{doc_id}/versions/{vid}", headers=alice)).json()
    assert detail["content_html"] == "<p>ok</p>" and detail["created_by"] is None

    res = await client.post(f"/api/documents/{doc_id}/versions/{vid}/restore", json={"version": 1}, headers=alice)
    assert res.status_code == 200
    assert res.json()["content_html"] == "<p>ok</p>" and res.json()["title"] == "Legacy"
