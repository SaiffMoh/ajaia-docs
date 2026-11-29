from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserOut


class ShareCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    role: Literal["viewer", "editor"]


class ShareOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user: UserOut
    role: Literal["viewer", "editor"]
    created_at: datetime
