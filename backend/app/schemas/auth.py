import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import UserOut

# Deliberately simple: email-validator rejects special-use TLDs such as the seeded ".test".
_EMAIL_RE = re.compile(r"[^@\s]{1,64}@[^@\s]+\.[^@\s.]+")


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(max_length=200)
    email: str = Field(max_length=320)
    # Strength (>= 10, letter + digit, <= 72 bytes for bcrypt) is checked in the service -> 422 WEAK_PASSWORD.
    password: str = Field(max_length=200)
    invite_code: str = Field(max_length=200)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not 1 <= len(v) <= 80:
            raise ValueError("Name must be 1-80 characters")
        return v

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL_RE.fullmatch(v):
            raise ValueError("Enter a valid email address")
        return v

    @field_validator("invite_code")
    @classmethod
    def _invite(cls, v: str) -> str:
        return v.strip()


class AuthConfigOut(BaseModel):
    signup_enabled: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserOut
