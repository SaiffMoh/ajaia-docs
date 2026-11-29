from fastapi import APIRouter, Response, status

from app.deps import CurrentUser, SessionDep
from app.schemas.project import MemberCreate, MemberOut, ProjectCreate, ProjectDetail, ProjectOut, ProjectUpdate
from app.services import projects as project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectOut])
async def list_projects(user: CurrentUser, session: SessionDep) -> list[ProjectOut]:
    return await project_service.list_projects(session, user)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(payload: ProjectCreate, user: CurrentUser, session: SessionDep) -> ProjectOut:
    return await project_service.create_project(session, user, payload)


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project_id: int, user: CurrentUser, session: SessionDep) -> ProjectDetail:
    return await project_service.get_project(session, user, project_id)


@router.patch("/{project_id}", response_model=ProjectOut)
async def rename_project(project_id: int, payload: ProjectUpdate, user: CurrentUser, session: SessionDep) -> ProjectOut:
    return await project_service.rename_project(session, user, project_id, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: int, user: CurrentUser, session: SessionDep) -> Response:
    await project_service.delete_project(session, user, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/members", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
async def upsert_member(project_id: int, payload: MemberCreate, user: CurrentUser, session: SessionDep) -> MemberOut:
    return await project_service.upsert_member(session, user, project_id, payload)


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(project_id: int, user_id: int, user: CurrentUser, session: SessionDep) -> Response:
    await project_service.remove_member(session, user, project_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
