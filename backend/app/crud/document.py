from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentShare, Project, ProjectMember, ShareRole

ReachableRow = tuple[Document, ShareRole | None, ShareRole | None, bool]


async def get(session: AsyncSession, document_id: int) -> Document | None:
    return await session.get(Document, document_id)


async def list_owned(session: AsyncSession, owner_id: int) -> list[Document]:
    stmt = select(Document).where(Document.owner_id == owner_id).order_by(Document.updated_at.desc(), Document.id.desc())
    return list(await session.scalars(stmt))


async def list_reachable_not_owned(session: AsyncSession, user_id: int) -> list[ReachableRow]:
    """Docs the user doesn't own but reaches via a direct share or a project, in one query.

    Returns raw grants (share role, project member role, is project owner); services/access.py
    turns them into the effective role.
    """
    is_project_owner = func.coalesce(Project.owner_id == user_id, False).label("is_project_owner")
    stmt = (
        select(Document, DocumentShare.role, ProjectMember.role, is_project_owner)
        .outerjoin(DocumentShare, (DocumentShare.document_id == Document.id) & (DocumentShare.user_id == user_id))
        .outerjoin(Project, Project.id == Document.project_id)
        .outerjoin(ProjectMember, (ProjectMember.project_id == Project.id) & (ProjectMember.user_id == user_id))
        .where(
            Document.owner_id != user_id,
            or_(DocumentShare.id.is_not(None), ProjectMember.id.is_not(None), Project.owner_id == user_id),
        )
        .order_by(Document.updated_at.desc(), Document.id.desc())
    )
    return [(r[0], r[1], r[2], bool(r[3])) for r in await session.execute(stmt)]


async def list_in_project(
    session: AsyncSession, project_id: int, user_id: int
) -> list[tuple[Document, ShareRole | None]]:
    """All documents in a project plus the user's direct share role on each (one query)."""
    stmt = (
        select(Document, DocumentShare.role)
        .outerjoin(DocumentShare, (DocumentShare.document_id == Document.id) & (DocumentShare.user_id == user_id))
        .where(Document.project_id == project_id)
        .order_by(Document.updated_at.desc(), Document.id.desc())
    )
    return [(r[0], r[1]) for r in await session.execute(stmt)]


def add(
    session: AsyncSession, *, owner_id: int, title: str, content_html: str = "", project_id: int | None = None
) -> Document:
    document = Document(owner_id=owner_id, title=title, content_html=content_html, project_id=project_id)
    session.add(document)
    return document


async def update_if_version(session: AsyncSession, document_id: int, expected_version: int, values: dict) -> bool:
    """Atomic compare-and-set: only writes when the stored version still matches."""
    stmt = (
        update(Document)
        .where(Document.id == document_id, Document.version == expected_version)
        .values(**values, version=Document.version + 1, updated_at=func.now())
        .execution_options(synchronize_session=False)
    )
    result = await session.execute(stmt)
    return result.rowcount == 1


async def set_project(session: AsyncSession, document_id: int, project_id: int | None) -> None:
    await session.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(project_id=project_id)
        .execution_options(synchronize_session=False)
    )


async def delete(session: AsyncSession, document: Document) -> None:
    await session.delete(document)
