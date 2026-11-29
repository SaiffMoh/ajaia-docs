from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ProjectMember, ShareRole


async def get(session: AsyncSession, project_id: int, user_id: int) -> ProjectMember | None:
    stmt = select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    return await session.scalar(stmt)


async def list_for_project(session: AsyncSession, project_id: int) -> list[ProjectMember]:
    stmt = select(ProjectMember).where(ProjectMember.project_id == project_id).order_by(ProjectMember.created_at, ProjectMember.id)
    return list(await session.scalars(stmt))


async def upsert(session: AsyncSession, *, project_id: int, user_id: int, role: ShareRole) -> None:
    stmt = insert(ProjectMember).values(project_id=project_id, user_id=user_id, role=role)
    stmt = stmt.on_conflict_do_update(constraint="uq_project_members_project_user", set_={"role": stmt.excluded.role})
    await session.execute(stmt)


async def remove(session: AsyncSession, project_id: int, user_id: int) -> bool:
    result = await session.execute(
        delete(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    )
    return result.rowcount == 1
