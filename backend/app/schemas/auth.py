from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=120)


class UserOut(BaseModel):
    id: int
    username: str
    role: str
    display_name: str
    student_id: int | None = None


class LoginResult(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
