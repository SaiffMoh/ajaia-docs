from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserOut


class VersionSummary(BaseModel):
    id: int
    version: int
    title: str
    created_at: datetime
    created_by: UserOut | None


class VersionDetail(VersionSummary):
    content_html: str


class RestoreIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
