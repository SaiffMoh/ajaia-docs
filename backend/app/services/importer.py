"""Convert uploaded .txt / .md / .docx files into sanitized HTML documents."""
import html
import io
import re
import zipfile
from pathlib import PurePath
from typing import Protocol

import mammoth
import markdown
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import MAX_DOCX_UNCOMPRESSED_BYTES, MAX_UPLOAD_BYTES
from app.core.errors import EmptyFile, FileTooLarge, ImportFailed, UnsupportedFileType
from app.models import User
from app.schemas.document import DocumentOut
from app.services import access
from app.services.documents import create_document

SUPPORTED_EXTENSIONS = {".txt", ".md", ".docx"}
CHUNK_SIZE = 64 * 1024


class AsyncReadable(Protocol):
    async def read(self, size: int = -1) -> bytes: ...


async def read_limited(file: AsyncReadable, limit: int = MAX_UPLOAD_BYTES) -> bytes:
    buffer = bytearray()
    while chunk := await file.read(CHUNK_SIZE):
        buffer.extend(chunk)
        if len(buffer) > limit:
            raise FileTooLarge(details={"max_bytes": limit})
    return bytes(buffer)


def decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def txt_to_html(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = []
    for block in re.split(r"\n[ \t]*\n", text):
        block = block.strip("\n")
        if block.strip():
            paragraphs.append("<p>" + html.escape(block).replace("\n", "<br>") + "</p>")
    return "".join(paragraphs)


def md_to_html(text: str) -> str:
    return markdown.markdown(text, extensions=["sane_lists"])


def _check_docx_archive(data: bytes) -> None:
    """Reject non-zip input and zip bombs before mammoth decompresses anything."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            total = sum(info.file_size for info in archive.infolist())
    except zipfile.BadZipFile as exc:
        raise ImportFailed("The .docx file could not be read") from exc
    if total > MAX_DOCX_UNCOMPRESSED_BYTES:
        raise ImportFailed("The .docx file expands to too much data", details={"max_uncompressed_bytes": MAX_DOCX_UNCOMPRESSED_BYTES})


def docx_to_html(data: bytes) -> str:
    _check_docx_archive(data)
    try:
        return mammoth.convert_to_html(io.BytesIO(data)).value
    except Exception as exc:  # mammoth surfaces assorted zip/xml errors
        raise ImportFailed("The .docx file could not be read") from exc


def convert(extension: str, data: bytes) -> str:
    if extension == ".docx":
        return docx_to_html(data)
    text = decode_text(data)
    return md_to_html(text) if extension == ".md" else txt_to_html(text)


async def import_file(
    session: AsyncSession, user: User, filename: str | None, file: AsyncReadable, project_id: int | None = None
) -> DocumentOut:
    name = PurePath(filename or "").name
    extension = PurePath(name).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileType(details={"extension": extension, "supported": sorted(SUPPORTED_EXTENSIONS)})

    if project_id is not None:  # fail fast before reading/converting; create_document re-checks
        await access.require_project_write(session, project_id, user)

    data = await read_limited(file)
    if not data.strip():
        raise EmptyFile()

    content_html = await run_in_threadpool(convert, extension, data)
    if not content_html.strip():
        raise ImportFailed("The file has no readable content")
    return await create_document(session, user, PurePath(name).stem, content_html, project_id=project_id)
