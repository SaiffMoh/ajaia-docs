from fastapi import APIRouter

from app.deps import CurrentUser, SessionDep
from app.schemas.user import UserOut
from app.services import users as user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
async def list_users(user: CurrentUser, session: SessionDep) -> list[UserOut]:
    return await user_service.list_teammates(session, user)
