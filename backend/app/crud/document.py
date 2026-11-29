from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentShare


async def get(session: AsyncSession, document_id: int) -> Document | None:
    return await session.get(Document, document_id)


async def list_owned(session: AsyncSession, owner_id: int) -> list[Document]:
    stmt = select(Document).where(Document.owner_id == owner_id).order_by(Document.updated_at.desc(), Document.id.desc())
    return list(await session.scalars(stmt))


async def list_shared_with(session: AsyncSession, user_id: int) -> list[tuple[Document, DocumentShare]]:
    stmt = (
        select(Document, DocumentShare)
        .join(DocumentShare, DocumentShare.document_id == Document.id)
        .where(DocumentShare.user_id == user_id)
        .order_by(Document.updated_at.desc(), Document.id.desc())
    )
    return [(row[0], row[1]) for row in await session.execute(stmt)]


def add(session: AsyncSession, *, owner_id: int, title: str, content_html: str = "") -> Document:
    document = Document(owner_id=owner_id, title=title, content_html=content_html)
    session.add(document)
    return document


async def update_if_version(session: AsyncSession, document_id: int, expected_version: int, values: dict) -> bool:
    """Atomic compare-and-set: only writes when the stored version still matches."""
    stmt = (
        update(Document)
        .where(Document.id == document_id, Document.version == expected_version)
        .values(**values, version=Document.version + 1, updated_at=func.now())
        .execution_options(synchronize_session=False)
    )
    result = await session.execute(stmt)
    return result.rowcount == 1


async def delete(session: AsyncSession, document: Document) -> None:
    await session.delete(document)
