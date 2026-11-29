from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import document_presence as presence_crud
from app.models import PresenceState, User
from app.schemas.presence import PresenceIn, PresenceOther, PresenceOut
from app.schemas.user import UserOut
from app.services import access


async def heartbeat(session: AsyncSession, user: User, document_id: int, payload: PresenceIn) -> PresenceOut:
    """Record the caller as present and report who else is active plus the doc's latest version."""
    document, _ = await access.require_read(session, document_id, user)
    await presence_crud.upsert(session, document_id=document_id, user_id=user.id, state=PresenceState(payload.state))
    await session.commit()

    others = await presence_crud.list_active_others(session, document_id, user.id)
    await session.refresh(document)  # pick up saves made by others since this session loaded it
    return PresenceOut(
        others=[
            PresenceOther(user=UserOut.model_validate(p.user), state=p.state.value, last_seen=p.last_seen)
            for p in others
        ],
        version=document.version,
        updated_at=document.updated_at,
        updated_by=UserOut.model_validate(document.updated_by) if document.updated_by else None,
    )


async def leave(session: AsyncSession, user: User, document_id: int) -> None:
    await access.require_read(session, document_id, user)
    await presence_crud.remove(session, document_id, user.id)
    await session.commit()
