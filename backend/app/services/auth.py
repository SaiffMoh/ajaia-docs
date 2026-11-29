import hmac

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core import ratelimit
from app.core.config import get_settings
from app.core.errors import EmailTaken, InvalidCredentials, InvalidInviteCode, SignupDisabled, WeakPassword
from app.core.security import DUMMY_PASSWORD_HASH, create_access_token, hash_password, verify_password
from app.crud import user as user_crud
from app.schemas.auth import AuthConfigOut, LoginIn, RegisterIn, TokenOut
from app.schemas.user import UserOut

MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_BYTES = 72  # bcrypt limit; bcrypt 5 raises above it
REGISTER_WINDOW_SECONDS = 10 * 60
LOGIN_WINDOW_SECONDS = 60


def _invite_code() -> str | None:
    code = get_settings().invite_code
    return code.strip() if code and code.strip() else None


def auth_config() -> AuthConfigOut:
    return AuthConfigOut(signup_enabled=_invite_code() is not None)


def _is_strong(password: str) -> bool:
    return (
        len(password) >= MIN_PASSWORD_LENGTH
        and len(password.encode()) <= MAX_PASSWORD_BYTES
        and any(c.isalpha() for c in password)
        and any(c.isdigit() for c in password)
    )


async def login(session: AsyncSession, payload: LoginIn, client_ip: str) -> TokenOut:
    ratelimit.hit(
        "login", client_ip, limit=get_settings().login_rate_limit_per_minute, window_seconds=LOGIN_WINDOW_SECONDS
    )
    user = await user_crud.get_by_email(session, payload.email)
    # Always run bcrypt (dummy hash for unknown emails) so timing doesn't reveal which emails exist.
    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    valid = await run_in_threadpool(verify_password, payload.password, password_hash)
    if user is None or not valid:
        raise InvalidCredentials()
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


async def register(session: AsyncSession, payload: RegisterIn, client_ip: str) -> TokenOut:
    # Count every attempt (including wrong codes) so the invite code cannot be brute-forced.
    ratelimit.hit(
        "register",
        client_ip,
        limit=get_settings().register_rate_limit_per_10_minutes,
        window_seconds=REGISTER_WINDOW_SECONDS,
    )
    expected = _invite_code()
    if expected is None:
        raise SignupDisabled()
    if not hmac.compare_digest(payload.invite_code.encode(), expected.encode()):
        raise InvalidInviteCode()
    if not _is_strong(payload.password):
        raise WeakPassword()
    # Revealing "taken" is acceptable here: only invite-code holders can reach this point.
    if await user_crud.get_by_email(session, payload.email) is not None:
        raise EmailTaken()

    password_hash = await run_in_threadpool(hash_password, payload.password)
    user = user_crud.add(session, email=payload.email, name=payload.name, password_hash=password_hash)
    try:
        await session.commit()
    except IntegrityError as exc:  # concurrent registration with the same email
        await session.rollback()
        raise EmailTaken() from exc
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))
