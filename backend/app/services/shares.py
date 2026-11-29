from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import CannotShareWithSelf, ShareNotFound, UserNotFound
from app.crud import document_share as share_crud
from app.crud import user as user_crud
from app.models import DocumentShare, ShareRole, User
from app.schemas.share import ShareCreate, ShareOut
from app.schemas.user import UserOut
from app.services import access


def to_out(share: DocumentShare) -> ShareOut:
    return ShareOut(user=UserOut.model_validate(share.user), role=share.role.value, created_at=share.created_at)


async def list_shares(session: AsyncSession, user: User, document_id: int) -> list[ShareOut]:
    await access.require_owner(session, document_id, user)
    return [to_out(s) for s in await share_crud.list_for_document(session, document_id)]


async def upsert_share(session: AsyncSession, user: User, document_id: int, payload: ShareCreate) -> ShareOut:
    document = await access.require_owner(session, document_id, user)
    target = await user_crud.get_by_email(session, payload.email)
    if target is None:
        raise UserNotFound(details={"email": payload.email.strip().lower()})
    if target.id == document.owner_id:
        raise CannotShareWithSelf()

    await share_crud.upsert(session, document_id=document_id, user_id=target.id, role=ShareRole(payload.role))
    await session.commit()
    share = await share_crud.get(session, document_id, target.id)
    await session.refresh(share)
    return to_out(share)


async def revoke_share(session: AsyncSession, user: User, document_id: int, user_id: int) -> None:
    await access.require_owner(session, document_id, user)
    share = await share_crud.get(session, document_id, user_id)
    if share is None:
        raise ShareNotFound()
    await share_crud.delete(session, share)
    await session.commit()
