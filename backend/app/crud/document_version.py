from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentVersion

COALESCE_WINDOW = text("interval '2 minutes'")
_NEWEST_FIRST = (DocumentVersion.created_at.desc(), DocumentVersion.id.desc())


async def latest_with_recency(session: AsyncSession, document_id: int) -> tuple[DocumentVersion | None, bool]:
    """Latest snapshot plus whether it is younger than the coalesce window (DB clock)."""
    is_recent = (DocumentVersion.created_at > func.now() - COALESCE_WINDOW).label("is_recent")
    stmt = select(DocumentVersion, is_recent).where(DocumentVersion.document_id == document_id).order_by(*_NEWEST_FIRST).limit(1)
    row = (await session.execute(stmt)).first()
    return (row[0], bool(row[1])) if row else (None, False)


async def list_for_document(session: AsyncSession, document_id: int) -> list[DocumentVersion]:
    stmt = select(DocumentVersion).where(DocumentVersion.document_id == document_id).order_by(*_NEWEST_FIRST)
    return list(await session.scalars(stmt))


async def get(session: AsyncSession, document_id: int, version_id: int) -> DocumentVersion | None:
    stmt = select(DocumentVersion).where(DocumentVersion.id == version_id, DocumentVersion.document_id == document_id)
    return await session.scalar(stmt)


def add_from(session: AsyncSession, document: Document, user_id: int | None) -> DocumentVersion:
    snapshot = DocumentVersion(
        document_id=document.id,
        version=document.version,
        title=document.title,
        content_html=document.content_html,
        created_by_id=user_id,
    )
    session.add(snapshot)
    return snapshot


def overwrite_from(snapshot: DocumentVersion, document: Document) -> None:
    snapshot.version = document.version
    snapshot.title = document.title
    snapshot.content_html = document.content_html


async def prune(session: AsyncSession, document_id: int, keep: int) -> None:
    keep_ids = (
        select(DocumentVersion.id)
        .where(DocumentVersion.document_id == document_id)
        .order_by(*_NEWEST_FIRST)
        .limit(keep)
        .scalar_subquery()
    )
    await session.execute(
        delete(DocumentVersion)
        .where(DocumentVersion.document_id == document_id, DocumentVersion.id.not_in(keep_ids))
        .execution_options(synchronize_session=False)
    )
