from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.user import UserOut

State = Literal["viewing", "editing"]


class PresenceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: State


class PresenceOther(BaseModel):
    user: UserOut
    state: State
    last_seen: datetime


class PresenceOut(BaseModel):
    others: list[PresenceOther]
    version: int
    updated_at: datetime
    updated_by: UserOut | None
