"""Single source of truth for document and project access.

Effective document role = highest of:
  owner (document owner) > direct share role > project role
  (project owner counts as editor; a member gets their member role).
No relationship -> 404 (never reveal that something exists). Insufficient role -> 403.
"""
from dataclasses import dataclass
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DocumentNotFound, Forbidden, ProjectNotFound
from app.crud import document as document_crud
from app.crud import document_share as share_crud
from app.crud import project as project_crud
from app.crud import project_member as member_crud
from app.models import Document, Project, ShareRole, User

Role = Literal["owner", "editor", "viewer"]
Via = Literal["owner", "share", "project"]
_RANK: dict[str, int] = {"viewer": 1, "editor": 2, "owner": 3}


@dataclass(frozen=True)
class Grant:
    role: Role
    via: Via


OWNER_GRANT = Grant("owner", "owner")


def project_role_of(is_project_owner: bool, member_role: ShareRole | None) -> Role | None:
    """A user's role on a project itself."""
    if is_project_owner:
        return "owner"
    return member_role.value if member_role else None


def effective_grant(is_owner: bool, share_role: ShareRole | None, project_role: Role | None) -> Grant | None:
    """Combine raw grants into the winning document role. On a tie the direct share wins."""
    if is_owner:
        return OWNER_GRANT
    candidates: list[Grant] = []
    if share_role is not None:
        candidates.append(Grant(share_role.value, "share"))
    if project_role is not None:
        # Project owner -> editor on the project's docs (not doc owner); member -> their role.
        candidates.append(Grant("editor" if project_role == "owner" else project_role, "project"))
    return max(candidates, key=lambda g: _RANK[g.role], default=None)  # max keeps the first on ties


# ---- projects --------------------------------------------------------------------------------

async def resolve_project_role(session: AsyncSession, project: Project, user: User) -> Role | None:
    if project.owner_id == user.id:
        return "owner"
    member = await member_crud.get(session, project.id, user.id)
    return member.role.value if member else None


async def require_project_read(session: AsyncSession, project_id: int, user: User) -> tuple[Project, Role]:
    project = await project_crud.get(session, project_id)
    role = await resolve_project_role(session, project, user) if project else None
    if project is None or role is None:
        raise ProjectNotFound()
    return project, role


async def require_project_write(session: AsyncSession, project_id: int, user: User) -> tuple[Project, Role]:
    """Project owner or editor: may add documents to the project."""
    project, role = await require_project_read(session, project_id, user)
    if role == "viewer":
        raise Forbidden("Viewers cannot add documents to this project")
    return project, role


async def require_project_owner(session: AsyncSession, project_id: int, user: User) -> Project:
    project, role = await require_project_read(session, project_id, user)
    if role != "owner":
        raise Forbidden("Only the project owner can do this")
    return project


# ---- documents -------------------------------------------------------------------------------

async def resolve_grant(session: AsyncSession, document: Document, user: User) -> Grant | None:
    if document.owner_id == user.id:
        return OWNER_GRANT
    share = await share_crud.get(session, document.id, user.id)
    project_role = await resolve_project_role(session, document.project, user) if document.project else None
    return effective_grant(False, share.role if share else None, project_role)


async def require_read(session: AsyncSession, document_id: int, user: User) -> tuple[Document, Grant]:
    document = await document_crud.get(session, document_id)
    grant = await resolve_grant(session, document, user) if document else None
    if document is None or grant is None:
        raise DocumentNotFound()
    return document, grant


async def require_write(session: AsyncSession, document_id: int, user: User) -> tuple[Document, Grant]:
    document, grant = await require_read(session, document_id, user)
    if grant.role == "viewer":
        raise Forbidden("Viewers cannot edit this document")
    return document, grant


async def require_owner(session: AsyncSession, document_id: int, user: User) -> Document:
    """Document owner only: delete, direct shares, moving between projects."""
    document, grant = await require_read(session, document_id, user)
    if grant.role != "owner":
        raise Forbidden("Only the owner can do this")
    return document


async def require_detach(session: AsyncSession, document_id: int, user: User) -> tuple[Document, Grant]:
    """Removing a doc from its project: the document owner or the owner of its current project."""
    document, grant = await require_read(session, document_id, user)
    if grant.role != "owner" and not (document.project and document.project.owner_id == user.id):
        raise Forbidden("Only the document owner or the project owner can remove it from the project")
    return document, grant
