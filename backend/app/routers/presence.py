from fastapi import APIRouter, Response, status

from app.deps import CurrentUser, SessionDep
from app.schemas.presence import PresenceIn, PresenceOut
from app.services import presence as presence_service

router = APIRouter(prefix="/documents/{document_id}/presence", tags=["presence"])


@router.post("", response_model=PresenceOut)
async def heartbeat(document_id: int, payload: PresenceIn, user: CurrentUser, session: SessionDep) -> PresenceOut:
    return await presence_service.heartbeat(session, user, document_id, payload)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def leave(document_id: int, user: CurrentUser, session: SessionDep) -> Response:
    await presence_service.leave(session, user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
