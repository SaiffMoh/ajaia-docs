import io
import zipfile

from docx import Document as DocxDocument

from app.core.config import MAX_UPLOAD_BYTES


async def _upload(client, headers, filename: str, data: bytes):
    return await client.post("/api/documents/import", files={"file": (filename, data)}, headers=headers)


async def test_markdown_import_produces_headings_and_lists(client, alice):
    md = b"# Title\n\nSome **bold** text.\n\n- one\n- two\n\n1. first\n2. second\n\n<script>alert(1)</script>\n"
    res = await _upload(client, alice, "Meeting Notes.MD", md)
    assert res.status_code == 201
    doc = res.json()
    assert doc["title"] == "Meeting Notes" and doc["my_role"] == "owner"
    html = doc["content_html"]
    assert "<h1>Title</h1>" in html and "<strong>bold</strong>" in html
    assert "<ul>" in html and "<ol>" in html and "<li>one</li>" in html
    assert "<script" not in html


def _docx_bytes() -> bytes:
    document = DocxDocument()
    document.add_heading("Quarterly report", level=1)
    document.add_paragraph("Intro paragraph.")
    document.add_paragraph("Alpha", style="List Bullet")
    document.add_paragraph("Beta", style="List Bullet")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


async def test_docx_import_produces_headings_and_lists(client, alice):
    res = await _upload(client, alice, "report.docx", _docx_bytes())
    assert res.status_code == 201
    html = res.json()["content_html"]
    assert "<h1>Quarterly report</h1>" in html
    assert "<ul><li>Alpha</li><li>Beta</li></ul>" in html


async def test_txt_import_escapes_and_splits_paragraphs(client, alice):
    res = await _upload(client, alice, "notes.txt", b"line one\nline two\n\n<b>not bold</b>")
    assert res.status_code == 201
    assert res.json()["content_html"] == "<p>line one<br>line two</p><p>&lt;b&gt;not bold&lt;/b&gt;</p>"


async def test_imported_doc_appears_in_owned_list(client, alice):
    doc = (await _upload(client, alice, "plan.md", b"# Plan")).json()
    owned = (await client.get("/api/documents", headers=alice)).json()["owned"]
    assert owned[0]["id"] == doc["id"]


async def test_unsupported_extension_is_415(client, alice):
    res = await _upload(client, alice, "virus.exe", b"MZ\x90\x00")
    assert res.status_code == 415 and res.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"


async def test_oversize_file_is_413(client, alice):
    res = await _upload(client, alice, "big.txt", b"a" * (MAX_UPLOAD_BYTES + 1))
    assert res.status_code == 413 and res.json()["error"]["code"] == "FILE_TOO_LARGE"


async def test_empty_file_is_422(client, alice):
    res = await _upload(client, alice, "empty.md", b"  \n")
    assert res.status_code == 422 and res.json()["error"]["code"] == "EMPTY_FILE"


async def test_corrupt_docx_is_import_failed(client, alice):
    res = await _upload(client, alice, "broken.docx", b"not a zip file")
    assert res.status_code == 422 and res.json()["error"]["code"] == "IMPORT_FAILED"


async def test_import_whose_html_exceeds_content_limit_is_413(client, alice):
    # 1 MB of '<' is within the upload limit but escapes to ~4 MB of HTML.
    res = await _upload(client, alice, "angles.txt", b"<" * (1024 * 1024))
    assert res.status_code == 413 and res.json()["error"]["code"] == "CONTENT_TOO_LARGE"


async def test_oversize_content_length_is_rejected_before_parsing(client, alice):
    request = client.build_request(
        "POST", "/api/documents/import", headers=alice, files={"file": ("small.txt", b"hello")}
    )
    request.headers["Content-Length"] = str(MAX_UPLOAD_BYTES + 1024 * 1024)
    res = await client.send(request)
    assert res.status_code == 413 and res.json()["error"]["code"] == "FILE_TOO_LARGE"


def _zip_bomb_docx() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", b"\0" * (51 * 1024 * 1024))
    return buffer.getvalue()


async def test_docx_zip_bomb_is_rejected(client, alice):
    data = _zip_bomb_docx()
    assert len(data) < MAX_UPLOAD_BYTES
    res = await _upload(client, alice, "bomb.docx", data)
    assert res.status_code == 422 and res.json()["error"]["code"] == "IMPORT_FAILED"
