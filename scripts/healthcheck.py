"""Script kiểm tra nhanh sức khỏe hệ thống khi đang chạy (Backend, Database, Frontend).

Chạy lệnh:
    python scripts/healthcheck.py
"""

from __future__ import annotations

import os
import sqlite3
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("DATABASE_PATH", str(BASE_DIR / "data" / "library.db")))
BACKEND_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000/api/health")
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://127.0.0.1:3000")


def check_db() -> bool:
    if not DB_PATH.exists():
        print(f"[FAIL] Chưa thấy database tại {DB_PATH}. Hãy chạy: python backend/init_db.py")
        return False
    try:
        conn = sqlite3.connect(DB_PATH)
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        conn.close()
        required = {"accounts", "books", "members", "loans"}
        missing = required - tables
        if missing:
            print(f"[FAIL] Thiếu bảng trong DB: {sorted(missing)}")
            return False
        print(f"[OK] SQLite DB ({DB_PATH}) đủ 4 bảng: {sorted(required)}")
        return True
    except Exception as exc:
        print(f"[FAIL] Lỗi đọc SQLite DB: {exc}")
        return False


def check_http(name: str, url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=3) as resp:
            print(f"[OK] {name} ({url}) -> HTTP {resp.status}")
            return 200 <= resp.status < 400
    except urllib.error.URLError as exc:
        print(f"[WARN] {name} ({url}) chưa phản hồi: {exc.reason}")
        return False


def main() -> int:
    ok_db = check_db()
    ok_be = check_http("Backend FastAPI", BACKEND_URL)
    ok_fe = check_http("Frontend Next.js", FRONTEND_URL)
    return 0 if (ok_db and ok_be and ok_fe) else 1


if __name__ == "__main__":
    sys.exit(main())
