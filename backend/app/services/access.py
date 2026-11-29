"""Single source of truth for document access.

No relationship to a document -> 404 (never reveal that it exists).
Insufficient role -> 403.
"""
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DocumentNotFound, Forbidden
from app.crud import document as document_crud
from app.crud import document_share as share_crud
from app.models import Document, User

Role = Literal["owner", "editor", "viewer"]


async def resolve_role(session: AsyncSession, document: Document, user: User) -> Role | None:
    if document.owner_id == user.id:
        return "owner"
    share = await share_crud.get(session, document.id, user.id)
    return share.role.value if share else None


async def require_read(session: AsyncSession, document_id: int, user: User) -> tuple[Document, Role]:
    document = await document_crud.get(session, document_id)
    role = await resolve_role(session, document, user) if document else None
    if document is None or role is None:
        raise DocumentNotFound()
    return document, role


async def require_write(session: AsyncSession, document_id: int, user: User) -> tuple[Document, Role]:
    document, role = await require_read(session, document_id, user)
    if role == "viewer":
        raise Forbidden("Viewers cannot edit this document")
    return document, role


async def require_owner(session: AsyncSession, document_id: int, user: User) -> Document:
    document, role = await require_read(session, document_id, user)
    if role != "owner":
        raise Forbidden("Only the owner can do this")
    return document
