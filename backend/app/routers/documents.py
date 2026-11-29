from fastapi import APIRouter, Response, UploadFile, status

from app.deps import CurrentUser, SessionDep
from app.schemas.document import DocumentCreate, DocumentLists, DocumentOut, DocumentUpdate
from app.services import documents as document_service
from app.services import importer

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=DocumentLists)
async def list_documents(user: CurrentUser, session: SessionDep) -> DocumentLists:
    return await document_service.list_documents(session, user)


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def create_document(user: CurrentUser, session: SessionDep, payload: DocumentCreate | None = None) -> DocumentOut:
    return await document_service.create_document(session, user, payload.title if payload else None)


@router.post("/import", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def import_document(file: UploadFile, user: CurrentUser, session: SessionDep) -> DocumentOut:
    return await importer.import_file(session, user, file.filename, file)


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(document_id: int, user: CurrentUser, session: SessionDep) -> DocumentOut:
    return await document_service.get_document(session, user, document_id)


@router.patch("/{document_id}", response_model=DocumentOut)
async def update_document(
    document_id: int, payload: DocumentUpdate, user: CurrentUser, session: SessionDep
) -> DocumentOut:
    return await document_service.update_document(session, user, document_id, payload)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: int, user: CurrentUser, session: SessionDep) -> Response:
    await document_service.delete_document(session, user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
