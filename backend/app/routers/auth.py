from fastapi import APIRouter, Request, status

from app.core.ratelimit import client_ip
from app.deps import CurrentUser, SessionDep
from app.schemas.auth import AuthConfigOut, LoginIn, RegisterIn, TokenOut
from app.schemas.user import UserOut
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/config", response_model=AuthConfigOut)
async def auth_config() -> AuthConfigOut:
    return auth_service.auth_config()


@router.post("/login", response_model=TokenOut)
async def login(payload: LoginIn, request: Request, session: SessionDep) -> TokenOut:
    return await auth_service.login(session, payload, client_ip(request))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterIn, request: Request, session: SessionDep) -> TokenOut:
    return await auth_service.register(session, payload, client_ip(request))


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
