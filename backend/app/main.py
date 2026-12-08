"""FastAPI application entry point for LibraFlow Backend."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from .config import APP_ENV, CORS_ORIGINS
from .db import check_database_health
from .routers.books import router as books_router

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


app.include_router(books_router)
