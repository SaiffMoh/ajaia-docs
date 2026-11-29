from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import DEFAULT_TITLE, MAX_CONTENT_BYTES, MAX_TITLE_LENGTH
from app.core.errors import ContentTooLarge, DocumentNotFound, VersionConflict
from app.core.sanitize import sanitize_html
from app.crud import document as document_crud
from app.models import Document, User
from app.schemas.document import DocSummary, DocumentLists, DocumentOut, DocumentUpdate, ProjectRef
from app.schemas.user import UserOut
from app.services import access, versions
from app.services.access import OWNER_GRANT, Grant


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


def _project_ref(document: Document) -> ProjectRef | None:
    return ProjectRef(id=document.project.id, name=document.project.name) if document.project else None


def to_out(document: Document, grant: Grant) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        title=document.title,
        content_html=document.content_html,
        version=document.version,
        created_at=document.created_at,
        updated_at=document.updated_at,
        owner=UserOut.model_validate(document.owner),
        my_role=grant.role,
        access_via=grant.via,
        project=_project_ref(document),
    )


def to_summary(document: Document, grant: Grant) -> DocSummary:
    return DocSummary(
        id=document.id,
        title=document.title,
        updated_at=document.updated_at,
        owner=UserOut.model_validate(document.owner),
        my_role=grant.role,
        access_via=grant.via,
        project=_project_ref(document),
    )


async def list_documents(session: AsyncSession, user: User) -> DocumentLists:
    owned = await document_crud.list_owned(session, user.id)
    shared = []
    for document, share_role, member_role, is_project_owner in await document_crud.list_reachable_not_owned(
        session, user.id
    ):
        grant = access.effective_grant(False, share_role, access.project_role_of(is_project_owner, member_role))
        if grant is not None:
            shared.append(to_summary(document, grant))
    return DocumentLists(owned=[to_summary(d, OWNER_GRANT) for d in owned], shared=shared)


async def create_document(
    session: AsyncSession, user: User, title: str | None, content_html: str = "", project_id: int | None = None
) -> DocumentOut:
    if project_id is not None:
        await access.require_project_write(session, project_id, user)
    document = document_crud.add(
        session,
        owner_id=user.id,
        title=clean_title(title),
        content_html=clean_content(content_html),
        project_id=project_id,
    )
    document.updated_by_id = user.id
    await session.flush()
    await session.refresh(document)
    await versions.record_snapshot(session, document, user.id)
    await session.commit()
    await session.refresh(document)
    return to_out(document, OWNER_GRANT)


async def get_document(session: AsyncSession, user: User, document_id: int) -> DocumentOut:
    document, grant = await access.require_read(session, document_id, user)
    return to_out(document, grant)


async def update_document(
    session: AsyncSession, user: User, document_id: int, payload: DocumentUpdate
) -> DocumentOut:
    document, grant = await access.require_write(session, document_id, user)

    values: dict = {}
    if payload.title is not None:
        values["title"] = clean_title(payload.title)
    if payload.content_html is not None:
        if len(payload.content_html.encode()) > MAX_CONTENT_BYTES:
            raise ContentTooLarge(details={"max_bytes": MAX_CONTENT_BYTES})
        values["content_html"] = clean_content(payload.content_html)

    if not values:  # nothing to change: don't bump the version
        out = to_out(document, grant)
        if document.version != payload.version:
            raise VersionConflict(details={"current": out.model_dump(mode="json")})
        return out

    return await _save(session, user, document, grant, payload.version, values)


async def restore_version(
    session: AsyncSession, user: User, document_id: int, version_id: int, expected_version: int
) -> DocumentOut:
    """Restore a snapshot through the same compare-and-set as PATCH; always records a new snapshot."""
    document, grant = await access.require_write(session, document_id, user)
    snapshot = await versions.get_snapshot(session, document_id, version_id)
    # Re-sanitize: snapshots may predate the current allowlist.
    values = {"title": snapshot.title, "content_html": clean_content(snapshot.content_html)}
    return await _save(session, user, document, grant, expected_version, values, coalesce=False)


async def move_to_project(
    session: AsyncSession, user: User, document_id: int, project_id: int | None
) -> DocumentOut:
    """Move into a project: document owner who owns/edits the target project.
    Detach (project_id=None): document owner or the owner of the document's current project.
    """
    if project_id is None:
        document, grant = await access.require_detach(session, document_id, user)
    else:
        document = await access.require_owner(session, document_id, user)
        await access.require_project_write(session, project_id, user)
        grant = OWNER_GRANT
    await document_crud.set_project(session, document.id, project_id)
    await session.commit()
    await session.refresh(document)
    # A project owner who detaches a doc may lose access; report the post-move role when there is one.
    return to_out(document, await access.resolve_grant(session, document, user) or grant)


async def _save(
    session: AsyncSession,
    user: User,
    document: Document,
    grant: Grant,
    expected_version: int,
    values: dict,
    *,
    coalesce: bool = True,
) -> DocumentOut:
    # Atomic compare-and-set on version; no read-modify-write race.
    values = {**values, "updated_by_id": user.id}
    updated = await document_crud.update_if_version(session, document.id, expected_version, values)
    if updated:
        await session.refresh(document)  # new state, same transaction
        await versions.record_snapshot(session, document, user.id, coalesce=coalesce)
    await session.commit()

    current = await document_crud.get(session, document.id)
    if current is None:
        raise DocumentNotFound()
    await session.refresh(current)
    out = to_out(current, grant)
    if not updated:
        raise VersionConflict(details={"current": out.model_dump(mode="json")})
    return out


async def delete_document(session: AsyncSession, user: User, document_id: int) -> None:
    document = await access.require_owner(session, document_id, user)
    await document_crud.delete(session, document)
    await session.commit()
