from fastapi import APIRouter, Response, status

from app.deps import CurrentUser, SessionDep
from app.schemas.share import ShareCreate, ShareOut
from app.services import shares as share_service

router = APIRouter(prefix="/documents/{document_id}/shares", tags=["shares"])


@router.get("", response_model=list[ShareOut])
async def list_shares(document_id: int, user: CurrentUser, session: SessionDep) -> list[ShareOut]:
    return await share_service.list_shares(session, user, document_id)


@router.post("", response_model=ShareOut, status_code=status.HTTP_201_CREATED)
async def upsert_share(document_id: int, payload: ShareCreate, user: CurrentUser, session: SessionDep) -> ShareOut:
    return await share_service.upsert_share(session, user, document_id, payload)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_share(document_id: int, user_id: int, user: CurrentUser, session: SessionDep) -> Response:
    await share_service.revoke_share(session, user, document_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
