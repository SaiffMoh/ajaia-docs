from tests.conftest import Q3, WELCOME, doc_id_by_title

PROJECT = "Product launch"  # alice owns; bob = editor, carol = viewer
CHECKLIST = "Launch checklist"  # alice's doc inside PROJECT


async def _project_id(client, headers, name=PROJECT) -> int:
    projects = (await client.get("/api/projects", headers=headers)).json()
    return next(p["id"] for p in projects if p["name"] == name)


async def _user_id(client, headers) -> int:
    return (await client.get("/api/auth/me", headers=headers)).json()["id"]


async def test_projects_list_shows_role_and_document_count(client, alice, bob, carol):
    for headers, role in ((alice, "owner"), (bob, "editor"), (carol, "viewer")):
        [project] = [p for p in (await client.get("/api/projects", headers=headers)).json() if p["name"] == PROJECT]
        assert project["my_role"] == role and project["document_count"] == 1
        assert project["owner"]["email"] == "alice@ajaia.test"


async def test_project_detail_lists_members_and_documents(client, carol):
    project_id = await _project_id(client, carol)
    detail = (await client.get(f"/api/projects/{project_id}", headers=carol)).json()
    assert detail["my_role"] == "viewer"
    assert {(m["user"]["email"], m["role"]) for m in detail["members"]} == {
        ("bob@ajaia.test", "editor"),
        ("carol@ajaia.test", "viewer"),
    }
    [doc] = detail["documents"]
    assert doc["title"] == CHECKLIST and doc["my_role"] == "viewer" and doc["access_via"] == "project"
    assert doc["project"] == {"id": project_id, "name": PROJECT}


async def test_viewer_member_reads_but_cannot_write(client, carol):
    doc_id = await doc_id_by_title(client, carol, CHECKLIST)
    res = await client.get(f"/api/documents/{doc_id}", headers=carol)
    assert res.status_code == 200
    assert res.json()["my_role"] == "viewer" and res.json()["access_via"] == "project"
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "title": "x"}, headers=carol)
    assert res.status_code == 403


async def test_editor_member_writes_but_cannot_delete_or_share(client, bob):
    doc_id = await doc_id_by_title(client, bob, CHECKLIST)
    res = await client.patch(f"/api/documents/{doc_id}", json={"version": 1, "content_html": "<p>bob</p>"}, headers=bob)
    assert res.status_code == 200 and res.json()["my_role"] == "editor"
    assert (await client.delete(f"/api/documents/{doc_id}", headers=bob)).status_code == 403
    res = await client.post(f"/api/documents/{doc_id}/shares", json={"email": "carol@ajaia.test", "role": "editor"}, headers=bob)
    assert res.status_code == 403


async def test_removed_member_loses_access(client, alice, carol):
    project_id = await _project_id(client, alice)
    doc_id = await doc_id_by_title(client, carol, CHECKLIST)
    carol_id = await _user_id(client, carol)
    assert (await client.delete(f"/api/projects/{project_id}/members/{carol_id}", headers=alice)).status_code == 204
    assert (await client.get(f"/api/documents/{doc_id}", headers=carol)).status_code == 404
    assert (await client.get(f"/api/projects/{project_id}", headers=carol)).status_code == 404
    titles = {d["title"] for d in (await client.get("/api/documents", headers=carol)).json()["shared"]}
    assert CHECKLIST not in titles


async def test_highest_role_wins(client, alice, carol):
    project_id = await _project_id(client, alice)
    doc_id = await doc_id_by_title(client, alice, CHECKLIST)
    await client.post(f"/api/documents/{doc_id}/shares", json={"email": "carol@ajaia.test", "role": "viewer"}, headers=alice)
    await client.post(f"/api/projects/{project_id}/members", json={"email": "carol@ajaia.test", "role": "editor"}, headers=alice)

    doc = (await client.get(f"/api/documents/{doc_id}", headers=carol)).json()
    assert (doc["my_role"], doc["access_via"]) == ("editor", "project")
    [summary] = [d for d in (await client.get("/api/documents", headers=carol)).json()["shared"] if d["id"] == doc_id]
    assert (summary["my_role"], summary["access_via"]) == ("editor", "project")

    # demote the project role: the direct share now decides
    await client.post(f"/api/projects/{project_id}/members", json={"email": "carol@ajaia.test", "role": "viewer"}, headers=alice)
    doc = (await client.get(f"/api/documents/{doc_id}", headers=carol)).json()
    assert (doc["my_role"], doc["access_via"]) == ("viewer", "share")


async def test_project_owner_is_editor_on_members_docs(client, alice, bob):
    project_id = await _project_id(client, alice)
    res = await client.post("/api/documents", json={"title": "Bob's draft", "project_id": project_id}, headers=bob)
    assert res.status_code == 201
    doc = res.json()
    assert doc["owner"]["email"] == "bob@ajaia.test" and doc["project"]["id"] == project_id
    seen = (await client.get(f"/api/documents/{doc['id']}", headers=alice)).json()
    assert (seen["my_role"], seen["access_via"]) == ("editor", "project")
    assert (await client.delete(f"/api/documents/{doc['id']}", headers=alice)).status_code == 403


async def test_delete_project_keeps_documents(client, alice, bob):
    project_id = await _project_id(client, alice)
    doc_id = await doc_id_by_title(client, alice, CHECKLIST)
    assert (await client.delete(f"/api/projects/{project_id}", headers=bob)).status_code == 403
    assert (await client.delete(f"/api/projects/{project_id}", headers=alice)).status_code == 204
    doc = (await client.get(f"/api/documents/{doc_id}", headers=alice)).json()
    assert doc["project"] is None
    assert (await client.get(f"/api/documents/{doc_id}", headers=bob)).status_code == 404


async def test_non_member_gets_404_on_project_and_its_docs(client, alice, bob):
    res = await client.post("/api/projects", json={"name": "Secret"}, headers=alice)
    assert res.status_code == 201 and res.json()["my_role"] == "owner"
    secret_id = res.json()["id"]
    doc = (await client.post("/api/documents", json={"title": "Hidden", "project_id": secret_id}, headers=alice)).json()

    res = await client.get(f"/api/projects/{secret_id}", headers=bob)
    assert res.status_code == 404 and res.json()["error"]["code"] == "PROJECT_NOT_FOUND"
    assert (await client.patch(f"/api/projects/{secret_id}", json={"name": "x"}, headers=bob)).status_code == 404
    assert (await client.get(f"/api/documents/{doc['id']}", headers=bob)).status_code == 404
    assert secret_id not in {p["id"] for p in (await client.get("/api/projects", headers=bob)).json()}


async def test_move_requires_doc_owner_and_editor_membership(client, alice, bob, carol):
    project_id = await _project_id(client, alice)
    welcome = await doc_id_by_title(client, alice, WELCOME)

    # bob is project editor but not the doc owner
    res = await client.put(f"/api/documents/{welcome}/project", json={"project_id": project_id}, headers=bob)
    assert res.status_code == 403

    # carol owns her doc but is only a viewer of the project
    carol_doc = (await client.post("/api/documents", json={"title": "Carol's"}, headers=carol)).json()
    res = await client.put(f"/api/documents/{carol_doc['id']}/project", json={"project_id": project_id}, headers=carol)
    assert res.status_code == 403

    # bob can't move into a project he isn't in
    secret_id = (await client.post("/api/projects", json={"name": "Secret"}, headers=alice)).json()["id"]
    bob_doc = (await client.post("/api/documents", json={"title": "Bob's"}, headers=bob)).json()
    res = await client.put(f"/api/documents/{bob_doc['id']}/project", json={"project_id": secret_id}, headers=bob)
    assert res.status_code == 404 and res.json()["error"]["code"] == "PROJECT_NOT_FOUND"

    # the owner moves in and out
    res = await client.put(f"/api/documents/{welcome}/project", json={"project_id": project_id}, headers=alice)
    assert res.status_code == 200 and res.json()["project"] == {"id": project_id, "name": PROJECT}
    assert (await client.get(f"/api/documents/{welcome}", headers=carol)).json()["access_via"] == "project"
    res = await client.put(f"/api/documents/{welcome}/project", json={"project_id": None}, headers=alice)
    assert res.status_code == 200 and res.json()["project"] is None


async def test_viewer_member_cannot_create_or_import_into_project(client, alice, carol):
    project_id = await _project_id(client, alice)
    res = await client.post("/api/documents", json={"title": "x", "project_id": project_id}, headers=carol)
    assert res.status_code == 403
    res = await client.post(
        "/api/documents/import",
        files={"file": ("a.md", b"# A")},
        data={"project_id": str(project_id)},
        headers=carol,
    )
    assert res.status_code == 403


async def test_editor_member_can_import_into_project(client, alice, bob):
    project_id = await _project_id(client, alice)
    res = await client.post(
        "/api/documents/import", files={"file": ("plan.md", b"# Plan")}, data={"project_id": str(project_id)}, headers=bob
    )
    assert res.status_code == 201
    assert res.json()["project"]["id"] == project_id and res.json()["owner"]["email"] == "bob@ajaia.test"


async def test_member_management_rules(client, alice, bob):
    project_id = await _project_id(client, alice)
    res = await client.post(f"/api/projects/{project_id}/members", json={"email": "alice@ajaia.test", "role": "editor"}, headers=alice)
    assert res.status_code == 422 and res.json()["error"]["code"] == "CANNOT_SHARE_WITH_SELF"
    res = await client.post(f"/api/projects/{project_id}/members", json={"email": "ghost@ajaia.test", "role": "editor"}, headers=alice)
    assert res.status_code == 404 and res.json()["error"]["code"] == "USER_NOT_FOUND"
    res = await client.post(f"/api/projects/{project_id}/members", json={"email": "carol@ajaia.test", "role": "editor"}, headers=bob)
    assert res.status_code == 403
    res = await client.post(f"/api/projects/{project_id}/members", json={"email": " CAROL@ajaia.test", "role": "editor"}, headers=alice)
    assert res.status_code == 201 and res.json() == {"user": res.json()["user"], "role": "editor"}
    assert (await client.delete(f"/api/projects/{project_id}/members/9999", headers=alice)).status_code == 404


async def test_rename_project_owner_only(client, alice, bob):
    project_id = await _project_id(client, alice)
    assert (await client.patch(f"/api/projects/{project_id}", json={"name": "x"}, headers=bob)).status_code == 403
    res = await client.patch(f"/api/projects/{project_id}", json={"name": "  Launch v2 "}, headers=alice)
    assert res.status_code == 200 and res.json()["name"] == "Launch v2" and res.json()["document_count"] == 1
    assert (await client.patch(f"/api/projects/{project_id}", json={"name": "   "}, headers=alice)).status_code == 422


async def test_direct_share_docs_keep_share_via(client, carol):
    doc = (await client.get(f"/api/documents/{await doc_id_by_title(client, carol, Q3)}", headers=carol)).json()
    assert (doc["my_role"], doc["access_via"], doc["project"]) == ("viewer", "share", None)


async def test_document_list_query_count_does_not_grow_with_documents(client, alice, bob):
    from sqlalchemy import event

    from app.database import engine

    project_id = await _project_id(client, alice)
    statements: list[str] = []

    def count(*args):
        statements.append(args[2])

    async def list_queries() -> int:
        statements.clear()
        event.listen(engine.sync_engine, "before_cursor_execute", count)
        try:
            assert (await client.get("/api/documents", headers=bob)).status_code == 200
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", count)
        return len(statements)

    before = await list_queries()
    for i in range(5):
        await client.post("/api/documents", json={"title": f"p{i}", "project_id": project_id}, headers=alice)
    assert await list_queries() == before


async def test_project_owner_can_detach_members_doc(client, alice, bob, carol):
    project_id = await _project_id(client, alice)
    doc = (await client.post("/api/documents", json={"title": "Bob's plan", "project_id": project_id}, headers=bob)).json()
    assert (await client.get(f"/api/documents/{doc['id']}", headers=carol)).status_code == 200

    res = await client.put(f"/api/documents/{doc['id']}/project", json={"project_id": None}, headers=alice)
    assert res.status_code == 200 and res.json()["project"] is None
    assert (await client.get(f"/api/documents/{doc['id']}", headers=carol)).status_code == 404
    assert (await client.get(f"/api/documents/{doc['id']}", headers=alice)).status_code == 404
    assert (await client.get(f"/api/documents/{doc['id']}", headers=bob)).json()["project"] is None


async def test_non_owner_member_cannot_detach(client, alice, bob):
    checklist = await doc_id_by_title(client, alice, CHECKLIST)  # alice's doc; bob is project editor
    res = await client.put(f"/api/documents/{checklist}/project", json={"project_id": None}, headers=bob)
    assert res.status_code == 403


async def test_project_owner_cannot_move_members_doc_elsewhere(client, alice, bob):
    project_id = await _project_id(client, alice)
    other = (await client.post("/api/projects", json={"name": "Other"}, headers=alice)).json()["id"]
    doc = (await client.post("/api/documents", json={"title": "Bob's", "project_id": project_id}, headers=bob)).json()
    res = await client.put(f"/api/documents/{doc['id']}/project", json={"project_id": other}, headers=alice)
    assert res.status_code == 403


async def test_seed_does_not_readd_removed_members(client, alice, carol):
    from app.database import SessionLocal
    from app.services.seed import seed_demo

    project_id = await _project_id(client, alice)
    carol_id = await _user_id(client, carol)
    await client.delete(f"/api/projects/{project_id}/members/{carol_id}", headers=alice)
    async with SessionLocal() as session:
        await seed_demo(session)
    assert (await client.get(f"/api/projects/{project_id}", headers=carol)).status_code == 404
