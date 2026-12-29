"""Application configuration loaded from backend/.env with safe defaults."""

from __future__ import annotations

import hashlib
import hmac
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


def is_production(env: str | None = None) -> bool:
    """Return True when APP_ENV indicates a production deployment (case-insensitive)."""
    raw = env if env is not None else os.environ.get("APP_ENV", APP_ENV)
    return raw.strip().lower() in {"production", "prod"}


def validate_jwt_secret(secret: str, *, production: bool) -> None:
    """Reject default or short signing secrets when running in production."""
    cleaned = secret.strip()
    if not cleaned:
        raise RuntimeError("JWT_SECRET không được để trống.")
    if production and (cleaned == _DEV_JWT_SECRET or len(cleaned) < 32):
        raise RuntimeError(
            "JWT_SECRET bắt buộc phải được cấu hình riêng (tối thiểu 32 ký tự) khi chạy production."
        )


def derive_subkey(master_secret: str, purpose: str) -> str:
    """Derive a domain-separated HMAC-SHA256 subkey from the master secret."""
    if not master_secret or not master_secret.strip():
        raise ValueError("Master secret không được để trống.")
    return hmac.new(
        master_secret.encode("utf-8"),
        purpose.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


APP_ENV: str = os.environ.get("APP_ENV", "development").strip() or "development"
IS_PRODUCTION: bool = is_production(APP_ENV)
APP_HOST: str = os.environ.get("APP_HOST", "127.0.0.1").strip() or "127.0.0.1"
APP_PORT: int = _parse_int("APP_PORT", 8000)

_IS_VERCEL: bool = bool(os.environ.get("VERCEL"))
IS_VERCEL: bool = _IS_VERCEL
COOKIE_SECURE: bool = IS_PRODUCTION or IS_VERCEL
_DEFAULT_DB: str = "/tmp/library.db" if _IS_VERCEL else "data/library.db"
_DEFAULT_EXPORT: str = "/tmp" if _IS_VERCEL else "data"

DATABASE_PATH: Path = _resolve_path(os.environ.get("DATABASE_PATH", _DEFAULT_DB))
EXPORT_DIR: Path = _resolve_path(os.environ.get("EXPORT_DIR", _DEFAULT_EXPORT))

_DEV_JWT_SECRET = "libraflow-dev-secret-change-me-at-least-32-chars"
JWT_SECRET: str = os.environ.get("JWT_SECRET", _DEV_JWT_SECRET).strip() or _DEV_JWT_SECRET
validate_jwt_secret(JWT_SECRET, production=IS_PRODUCTION)
SESSION_SIGNING_SECRET: str = derive_subkey(JWT_SECRET, "session-cookie-v1")
OTP_SIGNING_SECRET: str = derive_subkey(JWT_SECRET, "email-otp-v1")
JWT_EXPIRE_MINUTES: int = _parse_int("JWT_EXPIRE_MINUTES", 480)
SESSION_COOKIE_NAME: str = os.environ.get("SESSION_COOKIE_NAME", "libraflow_session").strip() or "libraflow_session"

_DEFAULT_CORS_ORIGINS = (
    "https://project-quan-ly-thu-vien.vercel.app"
    if IS_PRODUCTION
    else "http://localhost:3000,http://127.0.0.1:3000"
)
CORS_ORIGINS: list[str] = _parse_origins(
    os.environ.get("CORS_ORIGINS", _DEFAULT_CORS_ORIGINS)
)

LOAN_DAYS: int = _parse_int("LOAN_DAYS", 14)
RENEW_DAYS: int = _parse_int("RENEW_DAYS", 7)
MAX_ACTIVE_LOANS: int = _parse_int("MAX_ACTIVE_LOANS", 3)
FINE_PER_DAY: int = _parse_int("FINE_PER_DAY", 5000)
TRUSTED_PROXY_COUNT: int = max(0, _parse_int("TRUSTED_PROXY_COUNT", 1 if _IS_VERCEL else 0))


def get_database_path() -> Path:
    """Return the active SQLite database path, respecting runtime DATABASE_PATH overrides."""
    env_override = os.environ.get("DATABASE_PATH")
    if env_override and env_override.strip():
        return _resolve_path(env_override.strip())
    return DATABASE_PATH


def get_database_url() -> str | None:
    """Return PostgreSQL DATABASE_URL when configured and not overridden by local DATABASE_PATH."""
    if os.environ.get("DATABASE_PATH", "").strip():
        return None
    raw = os.environ.get("DATABASE_URL", "").strip()
    if raw.startswith(("postgres://", "postgresql://")):
        return raw
    return None
