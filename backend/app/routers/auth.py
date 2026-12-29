"""FastAPI router for authentication endpoints (register, login, logout, me)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from ..config import IS_PRODUCTION, JWT_EXPIRE_MINUTES, SESSION_COOKIE_NAME, TRUSTED_PROXY_COUNT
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
from ..services import auth_service, otp_service, rate_limit_service

router = APIRouter(prefix="/api/auth", tags=["Auth"])

_LOGIN_IP_LIMIT = 30
_LOGIN_FAILURE_LIMIT = 10
_OTP_IP_LIMIT = 20
_RATE_WINDOW_SECONDS = 900  # 15 minutes


def _client_ip(request: Request) -> str:
    if TRUSTED_PROXY_COUNT > 0:
        xff = request.headers.get("x-forwarded-for", "")
        parts = [p.strip() for p in xff.split(",") if p.strip()]
        if len(parts) >= TRUSTED_PROXY_COUNT:
            return parts[-TRUSTED_PROXY_COUNT]
    return request.client.host if request.client and request.client.host else "unknown"


def _set_session_cookie(response: Response, user: AuthUserOut) -> None:
    token_version = auth_service.get_account_token_version(user.id)
    token = create_session_token(
        {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "member_id": user.member_id,
            "token_version": token_version,
        }
    )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=IS_PRODUCTION,
        max_age=max(1, JWT_EXPIRE_MINUTES) * 60,
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=IS_PRODUCTION,
        path="/",
    )


@router.post("/register", response_model=AuthUserOut, status_code=status.HTTP_201_CREATED)
def post_register(
    payload: RegisterRequest,
    response: Response,
) -> AuthUserOut:
    """Direct registration without OTP; only available outside production when OTP_REQUIRED=false."""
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
    except (otp_service.OtpRateLimitError, rate_limit_service.RateLimitExceededError) as exc:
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
def post_register_request_otp(payload: RegisterOtpRequest, request: Request) -> OtpSentOut:
    """Validate registration data and email a six-digit OTP."""
    ip = _client_ip(request)
    try:
        rate_limit_service.check_and_increment(
            f"otp_reg_ip:{ip}",
            max_requests=_OTP_IP_LIMIT,
            window_seconds=_RATE_WINDOW_SECONDS,
        )
    except rate_limit_service.RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc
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
def post_login_request_otp(payload: EmailRequest, request: Request) -> OtpSentOut:
    """Email a login OTP to the address of an existing account."""
    ip = _client_ip(request)
    try:
        rate_limit_service.check_and_increment(
            f"otp_login_ip:{ip}",
            max_requests=_OTP_IP_LIMIT,
            window_seconds=_RATE_WINDOW_SECONDS,
        )
    except rate_limit_service.RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc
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
    request: Request,
    response: Response,
) -> AuthUserOut:
    """Authenticate a user and set an HttpOnly signed session cookie."""
    ip = _client_ip(request)
    acct_key = f"login_fail:{ip}:{payload.username.strip().lower()}"
    try:
        rate_limit_service.check_and_increment(
            f"login_ip:{ip}",
            max_requests=_LOGIN_IP_LIMIT,
            window_seconds=_RATE_WINDOW_SECONDS,
        )
        rate_limit_service.check_locked(
            acct_key,
            max_failures=_LOGIN_FAILURE_LIMIT,
            window_seconds=_RATE_WINDOW_SECONDS,
        )
    except rate_limit_service.RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc

    try:
        user = auth_service.authenticate_user(payload.username, payload.password)
    except PermissionError as exc:
        rate_limit_service.record_failure(
            acct_key,
            max_failures=_LOGIN_FAILURE_LIMIT,
            window_seconds=_RATE_WINDOW_SECONDS,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    rate_limit_service.reset_bucket(acct_key)
    _set_session_cookie(response, user)
    return user


@router.post("/logout", response_model=AuthMessageResponse)
def post_logout(
    response: Response,
    user: SessionUser = Depends(require_user),
) -> AuthMessageResponse:
    """Revoke server-side session token_version and clear the session cookie."""
    auth_service.increment_token_version(user.id)
    _clear_session_cookie(response)
    return AuthMessageResponse(message="Đã đăng xuất thành công.")


@router.get("/me", response_model=AuthUserOut)
def get_me(
    response: Response,
    user: SessionUser = Depends(require_user),
) -> AuthUserOut:
    """Return the currently authenticated user's profile and role from DB."""
    try:
        return auth_service.get_account_by_id(user.id)
    except LookupError as exc:
        _clear_session_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập không còn hợp lệ.",
        ) from exc
