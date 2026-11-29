"""Idempotent demo data: safe to run on every startup."""
from functools import lru_cache

from sqlalchemy import select
from starlette.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.sanitize import sanitize_html
from app.core.security import hash_password
from app.crud import document_share as share_crud
from app.crud import user as user_crud
from app.models import Document, ShareRole

DEMO_PASSWORD = "Password123!"
DEMO_USERS = [
    ("alice@ajaia.test", "Alice Anders"),
    ("bob@ajaia.test", "Bob Brown"),
    ("carol@ajaia.test", "Carol Chen"),
]
DEMO_DOCUMENTS = [
    (
        "Welcome to Ajaia Docs",
        "<h1>Welcome to Ajaia Docs</h1><p>This document is shared with <strong>Bob</strong> as an editor.</p>"
        "<ul><li>Write with <em>rich text</em></li><li>Import .txt, .md and .docx files</li>"
        "<li>Share with teammates as viewer or editor</li></ul>",
        "bob@ajaia.test",
        ShareRole.editor,
    ),
    (
        "Q3 Planning notes",
        "<h2>Q3 Planning notes</h2><p>Shared with <strong>Carol</strong> as a viewer.</p>"
        "<ol><li>Ship the editor</li><li>Collect feedback</li><li>Plan Q4</li></ol>",
        "carol@ajaia.test",
        ShareRole.viewer,
    ),
]


@lru_cache
def _demo_password_hash() -> str:
    return hash_password(DEMO_PASSWORD)


async def _demo_hash() -> str:
    return await run_in_threadpool(_demo_password_hash)


async def seed_demo(session: AsyncSession) -> None:
    users = {}
    for email, name in DEMO_USERS:
        user = await user_crud.get_by_email(session, email)
        if user is None:
            user = user_crud.add(session, email=email, name=name, password_hash=await _demo_hash())
        users[email] = user
    await session.flush()

    alice = users["alice@ajaia.test"]
    for title, content, share_email, role in DEMO_DOCUMENTS:
        document = await session.scalar(
            select(Document).where(Document.owner_id == alice.id, Document.title == title)
        )
        if document is None:
            document = Document(owner_id=alice.id, title=title, content_html=sanitize_html(content))
            session.add(document)
            await session.flush()
        recipient = users[share_email]
        if await share_crud.get(session, document.id, recipient.id) is None:
            share_crud.add(session, document_id=document.id, user_id=recipient.id, role=role)
    await session.commit()
