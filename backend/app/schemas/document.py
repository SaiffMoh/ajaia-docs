from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.config import MAX_TITLE_LENGTH
from app.schemas.user import UserOut

Role = Literal["owner", "editor", "viewer"]


class DocumentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=MAX_TITLE_LENGTH)


class DocumentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    title: str | None = Field(default=None, max_length=MAX_TITLE_LENGTH)
    content_html: str | None = None


class DocSummary(BaseModel):
    id: int
    title: str
    updated_at: datetime
    owner: UserOut
    my_role: Role


class DocumentOut(BaseModel):
    id: int
    title: str
    content_html: str
    version: int
    created_at: datetime
    updated_at: datetime
    owner: UserOut
    my_role: Role


class DocumentLists(BaseModel):
    owned: list[DocSummary]
    shared: list[DocSummary]
