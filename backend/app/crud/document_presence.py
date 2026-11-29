from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DocumentPresence, PresenceState

ACTIVE_WINDOW = text("interval '20 seconds'")


async def upsert(session: AsyncSession, *, document_id: int, user_id: int, state: PresenceState) -> None:
    """Heartbeat: insert or refresh the caller's row, stamped with the DB clock."""
    stmt = insert(DocumentPresence).values(document_id=document_id, user_id=user_id, state=state, last_seen=func.now())
    stmt = stmt.on_conflict_do_update(
        index_elements=[DocumentPresence.document_id, DocumentPresence.user_id],
        set_={"state": stmt.excluded.state, "last_seen": func.now()},
    )
    await session.execute(stmt)


async def list_active_others(session: AsyncSession, document_id: int, user_id: int) -> list[DocumentPresence]:
    stmt = (
        select(DocumentPresence)
        .where(
            DocumentPresence.document_id == document_id,
            DocumentPresence.user_id != user_id,
            DocumentPresence.last_seen > func.now() - ACTIVE_WINDOW,
        )
        .order_by(DocumentPresence.last_seen.desc())
    )
    return list(await session.scalars(stmt))


async def remove(session: AsyncSession, document_id: int, user_id: int) -> None:
    await session.execute(
        delete(DocumentPresence).where(DocumentPresence.document_id == document_id, DocumentPresence.user_id == user_id)
    )
