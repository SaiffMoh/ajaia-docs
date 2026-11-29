from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AiAssistIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    document_id: int
    action: Literal["summarize", "improve", "shorter", "continue"]
    # Upper bound here is a coarse guard; the real limit (AI_MAX_INPUT_CHARS) is enforced
    # in the service so it returns 413 AI_INPUT_TOO_LARGE instead of 422.
    text: str = Field(min_length=1, max_length=1_000_000)


class AiAssistOut(BaseModel):
    html: str
    provider: Literal["openrouter", "groq"]
    model: str


class AiStatusOut(BaseModel):
    available: bool
    providers: list[Literal["openrouter", "groq"]]
    reason: str | None
