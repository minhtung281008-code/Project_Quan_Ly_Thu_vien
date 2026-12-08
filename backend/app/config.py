"""Application configuration loaded from backend/.env with safe defaults."""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
ENV_FILE = BACKEND_DIR / ".env"


def _load_env_file(env_path: Path) -> None:
    """Load environment variables from .env without overriding existing env vars."""
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv  # type: ignore[import-not-found]

        load_dotenv(env_path, override=False)
        return
    except ImportError:
        pass

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(ENV_FILE)


def _resolve_path(raw_path: str) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()


def _parse_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


def _parse_origins(raw: str) -> list[str]:
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:3000", "http://127.0.0.1:3000"]


APP_ENV: str = os.environ.get("APP_ENV", "development").strip() or "development"
APP_HOST: str = os.environ.get("APP_HOST", "127.0.0.1").strip() or "127.0.0.1"
APP_PORT: int = _parse_int("APP_PORT", 8000)

_IS_VERCEL: bool = bool(os.environ.get("VERCEL"))
_DEFAULT_DB: str = "/tmp/library.db" if _IS_VERCEL else "data/library.db"
_DEFAULT_EXPORT: str = "/tmp" if _IS_VERCEL else "data"

DATABASE_PATH: Path = _resolve_path(os.environ.get("DATABASE_PATH", _DEFAULT_DB))
EXPORT_DIR: Path = _resolve_path(os.environ.get("EXPORT_DIR", _DEFAULT_EXPORT))

JWT_SECRET: str = (
    os.environ.get("JWT_SECRET", "libraflow-dev-secret-change-me-at-least-32-chars").strip()
    or "libraflow-dev-secret-change-me-at-least-32-chars"
)
JWT_EXPIRE_MINUTES: int = _parse_int("JWT_EXPIRE_MINUTES", 480)
SESSION_COOKIE_NAME: str = os.environ.get("SESSION_COOKIE_NAME", "libraflow_session").strip() or "libraflow_session"

CORS_ORIGINS: list[str] = _parse_origins(
    os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,https://project-quan-ly-thu-vien.vercel.app",
    )
)

LOAN_DAYS: int = _parse_int("LOAN_DAYS", 14)
RENEW_DAYS: int = _parse_int("RENEW_DAYS", 7)
MAX_ACTIVE_LOANS: int = _parse_int("MAX_ACTIVE_LOANS", 3)
FINE_PER_DAY: int = _parse_int("FINE_PER_DAY", 5000)


def get_database_path() -> Path:
    """Return the active SQLite database path, respecting runtime DATABASE_PATH overrides."""
    env_override = os.environ.get("DATABASE_PATH")
    if env_override and env_override.strip():
        return _resolve_path(env_override.strip())
    return DATABASE_PATH
