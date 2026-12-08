"""FastAPI router for authentication endpoints (register, login, logout, me)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..config import APP_ENV, JWT_EXPIRE_MINUTES, SESSION_COOKIE_NAME
from ..deps import SessionUser, create_session_token, require_user
from ..schemas.auth import (
    AuthMessageResponse,
    AuthUserOut,
    EmailRequest,
    LoginRequest,
    OtpSentOut,
    OtpVerifyRequest,
    RegisterOtpRequest,
    RegisterRequest,
)
from ..services import auth_service, otp_service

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
    """Direct registration without OTP; only available when OTP_REQUIRED=false."""
    if otp_service.otp_required():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Đăng ký cần xác thực OTP qua email. Vui lòng dùng bước gửi mã OTP.",
        )
    try:
        user = auth_service.register_reader(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    _set_session_cookie(response, user)
    return user


def _otp_call(func, *args):  # type: ignore[no-untyped-def]
    """Run an OTP service call and translate domain errors into HTTP errors."""
    try:
        return func(*args)
    except otp_service.OtpRateLimitError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/register/request-otp", response_model=OtpSentOut)
def post_register_request_otp(payload: RegisterOtpRequest) -> OtpSentOut:
    """Validate registration data and email a six-digit OTP."""
    return _otp_call(otp_service.request_register_otp, payload)


@router.post(
    "/register/verify-otp",
    response_model=AuthUserOut,
    status_code=status.HTTP_201_CREATED,
)
def post_register_verify_otp(payload: OtpVerifyRequest, response: Response) -> AuthUserOut:
    """Confirm the OTP, create the reader account, and set the session cookie."""
    user = _otp_call(otp_service.verify_register_otp, payload.email, payload.otp)
    _set_session_cookie(response, user)
    return user


@router.post("/login/request-otp", response_model=OtpSentOut)
def post_login_request_otp(payload: EmailRequest) -> OtpSentOut:
    """Email a login OTP to the address of an existing account."""
    return _otp_call(otp_service.request_login_otp, payload.email)


@router.post("/login/verify-otp", response_model=AuthUserOut)
def post_login_verify_otp(payload: OtpVerifyRequest, response: Response) -> AuthUserOut:
    """Sign in with an emailed OTP and set the session cookie."""
    user = _otp_call(otp_service.verify_login_otp, payload.email, payload.otp)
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
