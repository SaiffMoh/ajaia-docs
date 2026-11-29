from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import DEFAULT_TITLE, MAX_CONTENT_BYTES, MAX_TITLE_LENGTH
from app.core.errors import ContentTooLarge, DocumentNotFound, VersionConflict
from app.core.sanitize import sanitize_html
from app.crud import document as document_crud
from app.models import Document, User
from app.schemas.document import DocSummary, DocumentLists, DocumentOut, DocumentUpdate
from app.schemas.user import UserOut
from app.services import access
from app.services.access import Role


def clean_title(title: str | None) -> str:
    title = (title or "").strip()[:MAX_TITLE_LENGTH]
    return title or DEFAULT_TITLE


def clean_content(content_html: str) -> str:
    """Sanitize, then enforce the stored-size limit (covers saves and imports)."""
    if len(content_html.encode()) > MAX_CONTENT_BYTES * 4:  # cheap guard before sanitizing huge input
        raise ContentTooLarge(details={"max_bytes": MAX_CONTENT_BYTES})
    cleaned = sanitize_html(content_html)
    if len(cleaned.encode()) > MAX_CONTENT_BYTES:
        raise ContentTooLarge(details={"max_bytes": MAX_CONTENT_BYTES})
    return cleaned


def to_out(document: Document, role: Role) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        title=document.title,
        content_html=document.content_html,
        version=document.version,
        created_at=document.created_at,
        updated_at=document.updated_at,
        owner=UserOut.model_validate(document.owner),
        my_role=role,
    )


def to_summary(document: Document, role: Role) -> DocSummary:
    return DocSummary(
        id=document.id,
        title=document.title,
        updated_at=document.updated_at,
        owner=UserOut.model_validate(document.owner),
        my_role=role,
    )


async def list_documents(session: AsyncSession, user: User) -> DocumentLists:
    owned = await document_crud.list_owned(session, user.id)
    shared = await document_crud.list_shared_with(session, user.id)
    return DocumentLists(
        owned=[to_summary(d, "owner") for d in owned],
        shared=[to_summary(d, s.role.value) for d, s in shared],
    )


async def create_document(
    session: AsyncSession, user: User, title: str | None, content_html: str = ""
) -> DocumentOut:
    document = document_crud.add(
        session, owner_id=user.id, title=clean_title(title), content_html=clean_content(content_html)
    )
    await session.commit()
    await session.refresh(document)
    return to_out(document, "owner")


async def get_document(session: AsyncSession, user: User, document_id: int) -> DocumentOut:
    document, role = await access.require_read(session, document_id, user)
    return to_out(document, role)


async def update_document(
    session: AsyncSession, user: User, document_id: int, payload: DocumentUpdate
) -> DocumentOut:
    document, role = await access.require_write(session, document_id, user)

    values: dict = {}
    if payload.title is not None:
        values["title"] = clean_title(payload.title)
    if payload.content_html is not None:
        if len(payload.content_html.encode()) > MAX_CONTENT_BYTES:
            raise ContentTooLarge(details={"max_bytes": MAX_CONTENT_BYTES})
        values["content_html"] = clean_content(payload.content_html)

    if not values:  # nothing to change: don't bump the version
        out = to_out(document, role)
        if document.version != payload.version:
            raise VersionConflict(details={"current": out.model_dump(mode="json")})
        return out

    # Atomic compare-and-set on version; no read-modify-write race.
    updated = await document_crud.update_if_version(session, document_id, payload.version, values)
    await session.commit()

    current = await document_crud.get(session, document_id)
    if current is None:
        raise DocumentNotFound()
    await session.refresh(current)
    out = to_out(current, role)
    if not updated:
        raise VersionConflict(details={"current": out.model_dump(mode="json")})
    return out


async def delete_document(session: AsyncSession, user: User, document_id: int) -> None:
    document = await access.require_owner(session, document_id, user)
    await document_crud.delete(session, document)
    await session.commit()
