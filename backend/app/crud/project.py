from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, Project, ProjectMember
from app.models.document_share import ShareRole


async def get(session: AsyncSession, project_id: int) -> Project | None:
    return await session.get(Project, project_id)


def add(session: AsyncSession, *, owner_id: int, name: str) -> Project:
    project = Project(owner_id=owner_id, name=name)
    session.add(project)
    return project


async def list_for_user(session: AsyncSession, user_id: int) -> list[tuple[Project, ShareRole | None, int]]:
    """Projects the user owns or belongs to, with their membership role and document count (one query)."""
    document_count = (
        select(func.count(Document.id)).where(Document.project_id == Project.id).correlate(Project).scalar_subquery()
    )
    stmt = (
        select(Project, ProjectMember.role, document_count)
        .outerjoin(ProjectMember, (ProjectMember.project_id == Project.id) & (ProjectMember.user_id == user_id))
        .where(or_(Project.owner_id == user_id, ProjectMember.id.is_not(None)))
        .order_by(Project.updated_at.desc(), Project.id.desc())
    )
    return [(row[0], row[1], row[2]) for row in await session.execute(stmt)]


async def count_documents(session: AsyncSession, project_id: int) -> int:
    return await session.scalar(select(func.count(Document.id)).where(Document.project_id == project_id)) or 0


async def touch(session: AsyncSession, project_id: int, **values) -> None:
    await session.execute(update(Project).where(Project.id == project_id).values(**values, updated_at=func.now()))


async def delete_by_id(session: AsyncSession, project_id: int) -> None:
    # Core delete so the DB applies ON DELETE CASCADE (members) / SET NULL (documents.project_id).
    await session.execute(delete(Project).where(Project.id == project_id))
