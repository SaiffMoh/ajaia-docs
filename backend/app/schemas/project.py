from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.document import DocSummary, Role
from app.schemas.user import UserOut

MAX_PROJECT_NAME_LENGTH = 120


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=MAX_PROJECT_NAME_LENGTH)


class ProjectUpdate(ProjectCreate):
    pass


class MemberCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    role: Literal["viewer", "editor"]


class MemberOut(BaseModel):
    user: UserOut
    role: Literal["viewer", "editor"]


class ProjectOut(BaseModel):
    id: int
    name: str
    owner: UserOut
    my_role: Role
    document_count: int
    updated_at: datetime


class ProjectDetail(BaseModel):
    id: int
    name: str
    owner: UserOut
    my_role: Role
    members: list[MemberOut]
    documents: list[DocSummary]
