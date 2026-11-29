from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import CannotShareWithSelf, MemberNotFound, UserNotFound
from app.crud import document as document_crud
from app.crud import project as project_crud
from app.crud import project_member as member_crud
from app.crud import user as user_crud
from app.models import Project, ProjectMember, ShareRole, User
from app.schemas.project import MemberCreate, MemberOut, ProjectCreate, ProjectDetail, ProjectOut, ProjectUpdate
from app.schemas.user import UserOut
from app.services import access
from app.services.access import Role
from app.services.documents import to_summary


def to_out(project: Project, role: Role, document_count: int) -> ProjectOut:
    return ProjectOut(
        id=project.id,
        name=project.name,
        owner=UserOut.model_validate(project.owner),
        my_role=role,
        document_count=document_count,
        updated_at=project.updated_at,
    )


def member_out(member: ProjectMember) -> MemberOut:
    return MemberOut(user=UserOut.model_validate(member.user), role=member.role.value)


async def list_projects(session: AsyncSession, user: User) -> list[ProjectOut]:
    rows = await project_crud.list_for_user(session, user.id)
    return [
        to_out(project, access.project_role_of(project.owner_id == user.id, member_role), count)
        for project, member_role, count in rows
    ]


async def create_project(session: AsyncSession, user: User, payload: ProjectCreate) -> ProjectOut:
    project = project_crud.add(session, owner_id=user.id, name=payload.name)
    await session.commit()
    await session.refresh(project)
    return to_out(project, "owner", 0)


async def get_project(session: AsyncSession, user: User, project_id: int) -> ProjectDetail:
    project, role = await access.require_project_read(session, project_id, user)
    members = await member_crud.list_for_project(session, project_id)
    documents = []
    for document, share_role in await document_crud.list_in_project(session, project_id, user.id):
        grant = access.effective_grant(document.owner_id == user.id, share_role, role)
        if grant is not None:
            documents.append(to_summary(document, grant))
    return ProjectDetail(
        id=project.id,
        name=project.name,
        owner=UserOut.model_validate(project.owner),
        my_role=role,
        members=[member_out(m) for m in members],
        documents=documents,
    )


async def rename_project(session: AsyncSession, user: User, project_id: int, payload: ProjectUpdate) -> ProjectOut:
    project = await access.require_project_owner(session, project_id, user)
    await project_crud.touch(session, project_id, name=payload.name)
    await session.commit()
    await session.refresh(project)
    return to_out(project, "owner", await project_crud.count_documents(session, project_id))


async def delete_project(session: AsyncSession, user: User, project_id: int) -> None:
    """Documents stay with their owners; the FK sets their project_id to NULL."""
    await access.require_project_owner(session, project_id, user)
    await project_crud.delete_by_id(session, project_id)
    await session.commit()


async def upsert_member(session: AsyncSession, user: User, project_id: int, payload: MemberCreate) -> MemberOut:
    project = await access.require_project_owner(session, project_id, user)
    target = await user_crud.get_by_email(session, payload.email)
    if target is None:
        raise UserNotFound(details={"email": payload.email.strip().lower()})
    if target.id == project.owner_id:
        raise CannotShareWithSelf("You already own this project")
    await member_crud.upsert(session, project_id=project_id, user_id=target.id, role=ShareRole(payload.role))
    await project_crud.touch(session, project_id)
    await session.commit()
    member = await member_crud.get(session, project_id, target.id)
    await session.refresh(member)
    return member_out(member)


async def remove_member(session: AsyncSession, user: User, project_id: int, user_id: int) -> None:
    await access.require_project_owner(session, project_id, user)
    if not await member_crud.remove(session, project_id, user_id):
        raise MemberNotFound()
    await project_crud.touch(session, project_id)
    await session.commit()
