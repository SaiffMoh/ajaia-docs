from starlette.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import InvalidCredentials
from app.core.security import DUMMY_PASSWORD_HASH, create_access_token, verify_password
from app.crud import user as user_crud
from app.schemas.auth import LoginIn, TokenOut
from app.schemas.user import UserOut


async def login(session: AsyncSession, payload: LoginIn) -> TokenOut:
    user = await user_crud.get_by_email(session, payload.email)
    # Always run bcrypt (dummy hash for unknown emails) so timing doesn't reveal which emails exist.
    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    valid = await run_in_threadpool(verify_password, payload.password, password_hash)
    if user is None or not valid:
        raise InvalidCredentials()
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))
