from tests.conftest import Q3, WELCOME, doc_id_by_title


async def test_create_rename_and_reopen_document(client, alice):
    res = await client.post("/api/documents", json={}, headers=alice)
    assert res.status_code == 201
    doc = res.json()
    assert doc["title"] == "Untitled document" and doc["version"] == 1 and doc["my_role"] == "owner"

    res = await client.patch(f"/api/documents/{doc['id']}", json={"version": 1, "title": "Renamed"}, headers=alice)
    assert res.status_code == 200 and res.json()["version"] == 2

    reopened = (await client.get(f"/api/documents/{doc['id']}", headers=alice)).json()
    assert reopened["title"] == "Renamed"


async def test_title_over_200_chars_is_rejected(client, alice):
    res = await client.post("/api/documents", json={"title": "x" * 201}, headers=alice)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_stranger_gets_404_on_get_and_patch(client, carol, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)  # carol has no access
    res = await client.get(f"/api/documents/{doc_id}", headers=carol)
    assert res.status_code == 404 and res.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "title": "x"}, headers=carol)
    assert res.status_code == 404


async def test_viewer_cannot_patch(client, carol):
    doc_id = await doc_id_by_title(client, carol, Q3)
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": "<p>hi</p>"}, headers=carol)
    assert res.status_code == 403 and res.json()["error"]["code"] == "FORBIDDEN"


async def test_editor_can_patch(client, bob):
    doc_id = await doc_id_by_title(client, bob, WELCOME)
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": "<p>Bob was here</p>"}, headers=bob)
    assert res.status_code == 200
    assert res.json()["content_html"] == "<p>Bob was here</p>" and res.json()["my_role"] == "editor"


async def test_only_owner_can_delete(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    assert (await client.delete(f"/api/documents/{doc_id}", headers=bob)).status_code == 403
    assert (await client.delete(f"/api/documents/{doc_id}", headers=alice)).status_code == 204
    assert (await client.get(f"/api/documents/{doc_id}", headers=alice)).status_code == 404


async def test_shared_doc_appears_in_recipient_shared_not_owned(client, bob):
    lists = (await client.get("/api/documents", headers=bob)).json()
    assert lists["owned"] == []
    shared = {d["title"]: (d["my_role"], d["access_via"], d["owner"]["email"]) for d in lists["shared"]}
    assert shared[WELCOME] == ("editor", "share", "alice@ajaia.test")
    assert shared["Launch checklist"] == ("editor", "project", "alice@ajaia.test")


async def test_lists_sorted_by_updated_at_desc(client, alice):
    welcome = await doc_id_by_title(client, alice, WELCOME)
    await client.patch(f"/api/documents/{welcome}", json={"version": 1, "title": WELCOME}, headers=alice)
    owned = (await client.get("/api/documents", headers=alice)).json()["owned"]
    assert owned[0]["id"] == welcome


async def test_stale_version_returns_409_with_current_document(client, alice, bob):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    first = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": "<p>alice</p>"}, headers=alice)
    assert first.status_code == 200

    stale = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": "<p>bob</p>"}, headers=bob)
    assert stale.status_code == 409
    error = stale.json()["error"]
    assert error["code"] == "VERSION_CONFLICT"
    assert error["details"]["current"]["version"] == 2
    assert error["details"]["current"]["content_html"] == "<p>alice</p>"


async def test_patch_requires_version(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    res = await client.patch(f"/api/documents/{doc_id}", json={"title": "x"}, headers=alice)
    assert res.status_code == 422


async def test_content_over_1mb_is_rejected(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    body = {"version": 1, "content_html": "<p>" + "a" * (1024 * 1024) + "</p>"}
    res = await client.patch(f"/api/documents/{doc_id}", json=body, headers=alice)
    assert res.status_code == 413 and res.json()["error"]["code"] == "CONTENT_TOO_LARGE"


async def test_dangerous_html_is_stripped_on_save(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    dirty = (
        '<p>ok</p><script>alert(1)</script>'
        '<img src=x onerror="alert(1)">'
        '<a href="javascript:alert(1)">bad</a>'
        '<a href="https://example.com" onclick="x()">good</a>'
        '<h2 style="color:red">Head</h2>'
    )
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": dirty}, headers=alice)
    html = res.json()["content_html"]
    assert "<script" not in html and "alert(1)" not in html
    assert "onerror" not in html and "<img" not in html
    assert "javascript:" not in html and "onclick" not in html and "style" not in html
    assert '<a href="https://example.com" rel="noopener noreferrer">good</a>' in html
    assert "<h2>Head</h2>" in html


async def test_viewer_can_read(client, carol):
    doc_id = await doc_id_by_title(client, carol, Q3)
    res = await client.get(f"/api/documents/{doc_id}", headers=carol)
    assert res.status_code == 200 and res.json()["my_role"] == "viewer"


async def test_stranger_delete_is_404(client, alice, carol):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    assert (await client.delete(f"/api/documents/{doc_id}", headers=carol)).status_code == 404


async def test_patch_without_changes_does_not_bump_version(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1}, headers=alice)
    assert res.status_code == 200 and res.json()["version"] == 1
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 7}, headers=alice)
    assert res.status_code == 409


async def test_more_dangerous_markup_is_stripped(client, alice):
    doc_id = await doc_id_by_title(client, alice, WELCOME)
    dirty = (
        '<p title="t" lang="en">para</p>'
        '<a href="data:text/html;base64,PHNjcmlwdD4=">data</a>'
        '<iframe src="https://evil.example"></iframe>'
        '<style>p{color:red}</style>'
    )
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": dirty}, headers=alice)
    html = res.json()["content_html"]
    assert html.startswith("<p>para</p>")
    assert "data:" not in html and "<iframe" not in html and "evil" not in html
    assert "<style" not in html and "color:red" not in html
