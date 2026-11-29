import os
from collections.abc import AsyncIterator

from sqlalchemy.pool import NullPool

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings, normalize_database_url


class Base(DeclarativeBase):
    pass


_url, _connect_args = normalize_database_url(get_settings().database_url)
# Serverless (Vercel): each invocation may run on a fresh event loop, so pooled asyncpg
# connections can't be reused safely. Neon's pooler does the pooling instead.
_pool = {"poolclass": NullPool} if os.environ.get("VERCEL") else {"pool_pre_ping": True}
engine = create_async_engine(_url, connect_args=_connect_args, **_pool)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
