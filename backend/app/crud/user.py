from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def get(session: AsyncSession, user_id: int) -> User | None:
    return await session.get(User, user_id)


async def get_by_email(session: AsyncSession, email: str) -> User | None:
    return await session.scalar(select(User).where(User.email == email.strip().lower()))


async def list_except(session: AsyncSession, user_id: int) -> list[User]:
    result = await session.scalars(select(User).where(User.id != user_id).order_by(User.name))
    return list(result)


def add(session: AsyncSession, *, email: str, name: str, password_hash: str) -> User:
    user = User(email=email.strip().lower(), name=name, password_hash=password_hash)
    session.add(user)
    return user
