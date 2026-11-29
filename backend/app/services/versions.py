"""Version history: snapshot rule and read access to snapshots.

`record_snapshot` must be called inside the save transaction (before commit).
"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import VersionNotFound
from app.core.sanitize import sanitize_html
from app.crud import document_version as version_crud
from app.models import Document, DocumentVersion, User
from app.schemas.user import UserOut
from app.schemas.version import VersionDetail, VersionSummary
from app.services import access

MAX_SNAPSHOTS = 50


async def record_snapshot(session: AsyncSession, document: Document, user_id: int, *, coalesce: bool = True) -> None:
    """Coalesce into the latest snapshot if the same user made it < 2 min ago, else insert; keep the newest 50."""
    latest, is_recent = await version_crud.latest_with_recency(session, document.id)
    if coalesce and latest is not None and is_recent and latest.created_by_id == user_id:
        version_crud.overwrite_from(latest, document)
    else:
        version_crud.add_from(session, document, user_id)
    await session.flush()
    await version_crud.prune(session, document.id, MAX_SNAPSHOTS)


def to_summary(snapshot: DocumentVersion) -> VersionSummary:
    return VersionSummary(
        id=snapshot.id,
        version=snapshot.version,
        title=snapshot.title,
        created_at=snapshot.created_at,
        created_by=UserOut.model_validate(snapshot.created_by) if snapshot.created_by else None,
    )


def to_detail(snapshot: DocumentVersion) -> VersionDetail:
    return VersionDetail(**to_summary(snapshot).model_dump(), content_html=sanitize_html(snapshot.content_html))


async def get_snapshot(session: AsyncSession, document_id: int, version_id: int) -> DocumentVersion:
    snapshot = await version_crud.get(session, document_id, version_id)
    if snapshot is None:
        raise VersionNotFound()
    return snapshot


async def list_versions(session: AsyncSession, user: User, document_id: int) -> list[VersionSummary]:
    await access.require_read(session, document_id, user)
    return [to_summary(v) for v in await version_crud.list_for_document(session, document_id)]


async def get_version(session: AsyncSession, user: User, document_id: int, version_id: int) -> VersionDetail:
    await access.require_read(session, document_id, user)
    return to_detail(await get_snapshot(session, document_id, version_id))
