"""Script khởi tạo Database SQLite & dữ liệu mẫu cho LibraFlow.

Chạy lệnh:
    python backend/init_db.py
"""

from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("DATABASE_PATH", str(BASE_DIR / "data" / "library.db")))


def hash_password(password: str, iterations: int = 600_000) -> str:
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def init_database(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('librarian', 'reader')),
                member_id TEXT,
                email TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS email_otps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
                code_hash TEXT NOT NULL,
                payload TEXT,
                expires_at INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS books (
                book_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                year INTEGER NOT NULL,
                total INTEGER NOT NULL CHECK(total >= 1),
                available INTEGER NOT NULL CHECK(available >= 0),
                is_deleted INTEGER NOT NULL DEFAULT 0 CHECK(is_deleted IN (0, 1))
            );

            CREATE TABLE IF NOT EXISTS members (
                member_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                contact TEXT NOT NULL,
                is_deleted INTEGER NOT NULL DEFAULT 0 CHECK(is_deleted IN (0, 1))
            );

            CREATE TABLE IF NOT EXISTS loans (
                loan_id TEXT PRIMARY KEY,
                book_id TEXT NOT NULL,
                member_id TEXT NOT NULL,
                borrow_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                return_date TEXT,
                renew_count INTEGER NOT NULL DEFAULT 0,
                fine INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL CHECK(status IN ('pending', 'active', 'returned', 'rejected')),
                last_reminded_at TEXT,
                FOREIGN KEY (book_id) REFERENCES books(book_id),
                FOREIGN KEY (member_id) REFERENCES members(member_id)
            );
            """
        )

        # Seed tài khoản demo nếu bảng accounts đang trống
        count_acc = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        if count_acc == 0:
            conn.executemany(
                "INSERT INTO accounts (username, password_hash, full_name, role, member_id) VALUES (?, ?, ?, ?, ?)",
                [
                    ("admin", hash_password("123456"), "Thủ thư Tùng", "librarian", None),
                    ("minh", hash_password("123456"), "Thủ thư Minh", "librarian", None),
                    ("khiem", hash_password("123456"), "Thủ thư Khiêm", "librarian", None),
                    ("docgia1", hash_password("123456"), "Nguyễn Hoàng Nam", "reader", "DG001"),
                ],
            )

        # Seed bạn đọc mẫu nếu trống
        count_mem = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        if count_mem == 0:
            conn.executemany(
                "INSERT INTO members (member_id, name, contact, is_deleted) VALUES (?, ?, ?, 0)",
                [
                    ("DG001", "Nguyễn Hoàng Nam", "nam.nh@example.com"),
                    ("DG002", "Lê Thảo Vy", "vy.lt@example.com"),
                ],
            )

        # Seed sách mẫu nếu trống
        count_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        if count_books == 0:
            conn.executemany(
                "INSERT INTO books (book_id, title, author, category, year, total, available, is_deleted) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
                [
                    ("B001", "Lập trình Python căn bản", "Nguyễn Văn An", "Công nghệ thông tin", 2023, 5, 4),
                    ("B002", "Cấu trúc dữ liệu & Giải thuật", "Trần Minh Tuấn", "Công nghệ thông tin", 2022, 4, 4),
                    ("B003", "Clean Code", "Robert C. Martin", "Kỹ năng phần mềm", 2008, 3, 3),
                    ("B004", "Nhà giả kim", "Paulo Coelho", "Văn học", 2019, 6, 6),
                ],
            )

        conn.commit()
        print(f"[OK] Đã khởi tạo database tại: {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
