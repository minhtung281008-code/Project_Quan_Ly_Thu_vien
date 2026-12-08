"""FastAPI application entry point for LibraFlow Backend."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from .config import APP_ENV, CORS_ORIGINS, DATABASE_PATH
from .db import check_database_health

if not DATABASE_PATH.exists():
    try:
        from ..init_db import init_database
    except ImportError:
        from init_db import init_database  # type: ignore[no-redef]

    init_database(DATABASE_PATH)
from .routers.auth import router as auth_router
from .routers.books import router as books_router
from .routers.loans import router as loans_router
from .routers.members import router as members_router
from .routers.reader_loans import router as reader_loans_router
from .routers.stats import router as stats_router

app = FastAPI(
    title="LibraFlow API",
    version="2.0.0",
    description="REST API cho hệ thống quản lý thư viện LibraFlow V2.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Return service and SQLite database health status."""
    try:
        is_healthy = check_database_health()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Lỗi kết nối cơ sở dữ liệu: {exc}",
        ) from exc
    if not is_healthy:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cơ sở dữ liệu không phản hồi.",
        )
    return {
        "status": "ok",
        "database": "connected",
        "env": APP_ENV,
    }


app.include_router(auth_router)
app.include_router(books_router)
app.include_router(members_router)
# Register reader_loans BEFORE loans so /api/loans/my and /api/loans/request
# never collide with dynamic /api/loans/{loan_id} routes.
app.include_router(reader_loans_router)
app.include_router(loans_router)
app.include_router(stats_router)
