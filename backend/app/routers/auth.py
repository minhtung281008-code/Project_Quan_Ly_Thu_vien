"""FastAPI router for authentication endpoints (register, login, logout, me)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..config import APP_ENV, JWT_EXPIRE_MINUTES, SESSION_COOKIE_NAME
from ..deps import SessionUser, create_session_token, require_user
from ..schemas.auth import (
    AuthMessageResponse,
    AuthUserOut,
    LoginRequest,
    RegisterRequest,
)
from ..services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Auth"])


def _set_session_cookie(response: Response, user: AuthUserOut) -> None:
    token = create_session_token(
        {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "member_id": user.member_id,
        }
    )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=APP_ENV == "production",
        max_age=max(1, JWT_EXPIRE_MINUTES) * 60,
        path="/",
    )


@router.post("/register", response_model=AuthUserOut, status_code=status.HTTP_201_CREATED)
def post_register(
    payload: RegisterRequest,
    response: Response,
) -> AuthUserOut:
    """Register a new reader account (role='reader') and set session cookie."""
    try:
        user = auth_service.register_reader(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    _set_session_cookie(response, user)
    return user


@router.post("/login", response_model=AuthUserOut)
def post_login(
    payload: LoginRequest,
    response: Response,
) -> AuthUserOut:
    """Authenticate a user and set an HttpOnly signed session cookie."""
    try:
        user = auth_service.authenticate_user(payload.username, payload.password)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    _set_session_cookie(response, user)
    return user


@router.post("/logout", response_model=AuthMessageResponse)
def post_logout(
    response: Response,
    _user: SessionUser = Depends(require_user),
) -> AuthMessageResponse:
    """Clear the session cookie for the authenticated user."""
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=APP_ENV == "production",
        path="/",
    )
    return AuthMessageResponse(message="Đã đăng xuất thành công.")


@router.get("/me", response_model=AuthUserOut)
def get_me(user: SessionUser = Depends(require_user)) -> AuthUserOut:
    """Return the currently authenticated user's profile and role."""
    try:
        return auth_service.get_account_by_id(user.id)
    except LookupError:
        return AuthUserOut(
            id=user.id,
            username=user.username,
            full_name=user.full_name,
            role=user.role,
            member_id=user.member_id,
        )
