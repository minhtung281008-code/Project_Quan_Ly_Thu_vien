"""Cấu hình đường dẫn và hằng số nghiệp vụ cho LibraFlow."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
STATIC_DIR: Path = BASE_DIR / "static"

BOOKS_PATH: Path = DATA_DIR / "books.txt"
ACCOUNTS_PATH: Path = DATA_DIR / "accounts.txt"
LOANS_PATH: Path = DATA_DIR / "loans.dat"

LOAN_DAYS: int = 14
FINE_PER_DAY: int = 5000
MAX_ACTIVE_LOANS_PER_READER: int = 3

PBKDF2_ITERATIONS: int = 600_000
SESSION_COOKIE_NAME: str = "libraflow_session"
SESSION_TTL_SECONDS: int = 60 * 60 * 8
SESSION_SECRET: str = os.environ.get(
    "LIBRAFLOW_SECRET", "libraflow-local-dev-secret-change-in-prod"
)
