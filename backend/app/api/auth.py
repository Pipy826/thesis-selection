from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.security import create_access_token, get_current_user, verify_password
from ..db import get_session
from ..models import UserAccount
from ..schemas.auth import LoginRequest, LoginResult, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


def serialize_user(user: UserAccount) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        role=user.role,
        display_name=user.display_name,
        student_id=user.student_id,
    )


@router.post("/login", response_model=LoginResult)
def login(payload: LoginRequest, session: Session = Depends(get_session)) -> LoginResult:
    user = session.query(UserAccount).filter(UserAccount.username == payload.username).first()
    if not user or not user.active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    return LoginResult(access_token=create_access_token(user), user=serialize_user(user))


@router.get("/me", response_model=UserOut)
def me(user: UserAccount = Depends(get_current_user)) -> UserOut:
    return serialize_user(user)
