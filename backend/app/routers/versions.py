from fastapi import APIRouter

from app.deps import CurrentUser, SessionDep
from app.schemas.document import DocumentOut
from app.schemas.version import RestoreIn, VersionDetail, VersionSummary
from app.services import documents as document_service
from app.services import versions as version_service

router = APIRouter(prefix="/documents/{document_id}/versions", tags=["versions"])


@router.get("", response_model=list[VersionSummary])
async def list_versions(document_id: int, user: CurrentUser, session: SessionDep) -> list[VersionSummary]:
    return await version_service.list_versions(session, user, document_id)


@router.get("/{version_id}", response_model=VersionDetail)
async def get_version(document_id: int, version_id: int, user: CurrentUser, session: SessionDep) -> VersionDetail:
    return await version_service.get_version(session, user, document_id, version_id)


@router.post("/{version_id}/restore", response_model=DocumentOut)
async def restore_version(
    document_id: int, version_id: int, payload: RestoreIn, user: CurrentUser, session: SessionDep
) -> DocumentOut:
    return await document_service.restore_version(session, user, document_id, version_id, payload.version)
