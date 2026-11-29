from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DocumentShare, ShareRole


async def get(session: AsyncSession, document_id: int, user_id: int) -> DocumentShare | None:
    stmt = select(DocumentShare).where(DocumentShare.document_id == document_id, DocumentShare.user_id == user_id)
    return await session.scalar(stmt)


async def list_for_document(session: AsyncSession, document_id: int) -> list[DocumentShare]:
    stmt = select(DocumentShare).where(DocumentShare.document_id == document_id).order_by(DocumentShare.created_at)
    return list(await session.scalars(stmt))


def add(session: AsyncSession, *, document_id: int, user_id: int, role: ShareRole) -> DocumentShare:
    share = DocumentShare(document_id=document_id, user_id=user_id, role=role)
    session.add(share)
    return share


async def upsert(session: AsyncSession, *, document_id: int, user_id: int, role: ShareRole) -> None:
    """Atomic create-or-update of a user's role on a document."""
    stmt = insert(DocumentShare).values(document_id=document_id, user_id=user_id, role=role)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_document_shares_document_user", set_={"role": stmt.excluded.role}
    )
    await session.execute(stmt)


async def delete(session: AsyncSession, share: DocumentShare) -> None:
    await session.delete(share)
