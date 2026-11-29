from fastapi import APIRouter

from app.deps import CurrentUser, SessionDep
from app.schemas.ai import AiAssistIn, AiAssistOut, AiStatusOut
from app.services.ai import service as ai_service

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status", response_model=AiStatusOut)
async def ai_status(_: CurrentUser) -> AiStatusOut:
    return AiStatusOut(**ai_service.status())


@router.post("/assist", response_model=AiAssistOut)
async def ai_assist(payload: AiAssistIn, user: CurrentUser, session: SessionDep) -> AiAssistOut:
    result = await ai_service.assist(session, user, payload.document_id, payload.action, payload.text)
    return AiAssistOut(**result)
