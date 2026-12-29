"""FastAPI application entry point for LibraFlow Backend."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import (
    CORS_ORIGINS,
    DATABASE_PATH,
    IS_PRODUCTION,
    IS_VERCEL,
    SESSION_COOKIE_NAME,
    get_database_url,
)
from .db import check_database_health

_DB_INITIALIZED = False


def _ensure_database_initialized() -> None:
    global _DB_INITIALIZED
    if _DB_INITIALIZED:
        return
    if get_database_url() or not DATABASE_PATH.exists():
        try:
            from ..init_db import init_database
        except ImportError:
            from init_db import init_database  # type: ignore[no-redef]

        init_database(None if get_database_url() else DATABASE_PATH)
    _DB_INITIALIZED = True


_ensure_database_initialized()
from .routers.auth import router as auth_router
from .routers.books import router as books_router
from .routers.loans import router as loans_router
from .routers.members import router as members_router
from .routers.reader_loans import router as reader_loans_router
from .routers.stats import router as stats_router

import re as _re

_ALLOWED_ORIGINS = {origin.rstrip("/") for origin in CORS_ORIGINS}
_VERCEL_ORIGIN_REGEX = (
    r"^https://project-quan-ly-thu-vien(?:-[a-z0-9]+)?-dmtdz\.vercel\.app$"
    if IS_VERCEL
    else None
)
_VERCEL_ORIGIN_PATTERN = _re.compile(_VERCEL_ORIGIN_REGEX) if _VERCEL_ORIGIN_REGEX else None
_STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _is_origin_allowed(origin: str) -> bool:
    if origin in _ALLOWED_ORIGINS:
        return True
    if _VERCEL_ORIGIN_PATTERN is not None and _VERCEL_ORIGIN_PATTERN.match(origin):
        return True
    return False


app = FastAPI(
    title="LibraFlow API",
    version="2.0.0",
    description="REST API cho hệ thống quản lý thư viện LibraFlow V2.",
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None,
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=_VERCEL_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Requested-With"],
)


@app.middleware("http")
async def security_and_csrf_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
    """Enforce defense-in-depth CSRF checks on cookie-authenticated mutations and attach security headers."""
    if (
        request.method in _STATE_CHANGING_METHODS
        and SESSION_COOKIE_NAME in request.cookies
    ):
        fetch_site = request.headers.get("sec-fetch-site", "").strip().lower()
        if fetch_site == "cross-site":
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "Yêu cầu bị từ chối do vi phạm chính sách CSRF (cross-site)."},
            )
        origin = request.headers.get("origin", "").strip().rstrip("/")
        if origin and not _is_origin_allowed(origin):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "Yêu cầu bị từ chối do Origin không hợp lệ."},
            )

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    if request.url.path.startswith("/api/auth"):
        response.headers["Cache-Control"] = "no-store"
    if IS_PRODUCTION:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


@app.get("/api/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Return service and SQLite database health status without leaking internals."""
    try:
        is_healthy = check_database_health()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Lỗi kết nối cơ sở dữ liệu.",
        ) from exc
    if not is_healthy:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cơ sở dữ liệu không phản hồi.",
        )
    return {
        "status": "ok",
        "database": "connected",
    }


app.include_router(auth_router)
app.include_router(books_router)
app.include_router(members_router)
# Register reader_loans BEFORE loans so /api/loans/my and /api/loans/request
# never collide with dynamic /api/loans/{loan_id} routes.
app.include_router(reader_loans_router)
app.include_router(loans_router)
app.include_router(stats_router)
