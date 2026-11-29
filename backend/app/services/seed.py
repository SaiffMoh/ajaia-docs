"""Idempotent demo data: safe to run on every startup."""
from functools import lru_cache

from sqlalchemy import select
from starlette.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.sanitize import sanitize_html
from app.core.security import hash_password
from app.crud import document_share as share_crud
from app.crud import user as user_crud
from app.crud import project_member as member_crud
from app.models import Document, Project, ShareRole
from app.services.versions import record_snapshot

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


DEMO_PROJECT = "Product launch"
DEMO_PROJECT_MEMBERS = [("bob@ajaia.test", ShareRole.editor), ("carol@ajaia.test", ShareRole.viewer)]
DEMO_PROJECT_DOC = (
    "Launch checklist",
    "<h1>Launch checklist</h1><p>Lives in the <strong>Product launch</strong> project: "
    "Bob edits and Carol views through project membership.</p>"
    "<ul><li>Final QA pass</li><li>Release notes</li><li>Announce to the team</li></ul>",
)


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
            document = Document(
                owner_id=alice.id, updated_by_id=alice.id, title=title, content_html=sanitize_html(content)
            )
            session.add(document)
            await session.flush()
            await session.refresh(document)
            await record_snapshot(session, document, alice.id)
        recipient = users[share_email]
        if await share_crud.get(session, document.id, recipient.id) is None:
            share_crud.add(session, document_id=document.id, user_id=recipient.id, role=role)

    await _seed_project(session, alice.id, users)
    await session.commit()


async def _seed_project(session: AsyncSession, alice_id: int, users: dict) -> None:
    project = await session.scalar(select(Project).where(Project.owner_id == alice_id, Project.name == DEMO_PROJECT))
    if project is None:  # members only on first creation, so removed members stay removed
        project = Project(owner_id=alice_id, name=DEMO_PROJECT)
        session.add(project)
        await session.flush()
        for email, role in DEMO_PROJECT_MEMBERS:
            await member_crud.upsert(session, project_id=project.id, user_id=users[email].id, role=role)

    title, content = DEMO_PROJECT_DOC
    document = await session.scalar(select(Document).where(Document.owner_id == alice_id, Document.title == title))
    if document is None:
        document = Document(
            owner_id=alice_id,
            updated_by_id=alice_id,
            project_id=project.id,
            title=title,
            content_html=sanitize_html(content),
        )
        session.add(document)
        await session.flush()
        await session.refresh(document)
        await record_snapshot(session, document, alice_id)
