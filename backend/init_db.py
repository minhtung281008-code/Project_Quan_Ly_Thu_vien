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

# 43 môn học thuộc ngành Khoa học dữ liệu ứng dụng — Đại học FPT
SEED_BOOKS: list[tuple[str, str, str, str, int, int, int]] = [
    # Nền tảng CNTT & Lập trình (9)
    ("CSI106", "Nhập môn Khoa học Máy tính (Introduction to Computer Science)", "ĐH FPT · Khoa CNTT", "Nền tảng CNTT & Lập trình", 2024, 8, 8),
    ("PFP191", "Cơ sở lập trình với Python (Programming Fundamentals with Python)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Nền tảng CNTT & Lập trình", 2024, 10, 10),
    ("PRF192", "Cơ sở lập trình C (Programming Fundamentals)", "ĐH FPT · Khoa CNTT", "Nền tảng CNTT & Lập trình", 2023, 8, 8),
    ("PRO192", "Lập trình hướng đối tượng (Object-Oriented Programming)", "ĐH FPT · Khoa CNTT", "Nền tảng CNTT & Lập trình", 2023, 8, 8),
    ("CEA201", "Tổ chức và Kiến trúc máy tính (Computer Organization & Architecture)", "ĐH FPT · Khoa CNTT", "Nền tảng CNTT & Lập trình", 2023, 6, 6),
    ("OSG202", "Hệ điều hành (Operating Systems)", "ĐH FPT · Khoa CNTT", "Nền tảng CNTT & Lập trình", 2023, 6, 6),
    ("NWC204", "Mạng máy tính (Computer Networking)", "ĐH FPT · Khoa CNTT", "Nền tảng CNTT & Lập trình", 2023, 6, 6),
    ("CSD203", "Cấu trúc dữ liệu và Giải thuật với Python (DSA with Python)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Nền tảng CNTT & Lập trình", 2024, 8, 8),
    ("SWE201c", "Nhập môn Kỹ thuật phần mềm (Introduction to Software Engineering)", "ĐH FPT · Khoa CNTT", "Nền tảng CNTT & Lập trình", 2024, 6, 6),
    # Toán học & Thống kê Dữ liệu (6)
    ("MAE101", "Toán cho Kỹ sư (Mathematics for Engineering)", "ĐH FPT · Bộ môn Toán", "Toán học & Thống kê Dữ liệu", 2023, 8, 8),
    ("MAD101", "Toán rời rạc (Discrete Mathematics)", "ĐH FPT · Bộ môn Toán", "Toán học & Thống kê Dữ liệu", 2023, 8, 8),
    ("MAS291", "Xác suất và Thống kê (Statistics and Probability)", "ĐH FPT · Bộ môn Toán", "Toán học & Thống kê Dữ liệu", 2024, 9, 9),
    ("MAI391", "Toán học cho Trí tuệ nhân tạo (Mathematics for Machine Learning)", "ĐH FPT · Bộ môn Toán", "Toán học & Thống kê Dữ liệu", 2024, 7, 7),
    ("STA301", "Thống kê ứng dụng cho Khoa học dữ liệu (Applied Statistics)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Toán học & Thống kê Dữ liệu", 2024, 6, 6),
    ("OPT301", "Tối ưu hóa cho Khoa học dữ liệu (Optimization for Data Science)", "ĐH FPT · Bộ môn Toán", "Toán học & Thống kê Dữ liệu", 2025, 5, 5),
    # Cơ sở dữ liệu & Kỹ thuật dữ liệu (8)
    ("DBI202", "Nhập môn Hệ cơ sở dữ liệu (Introduction to Databases)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2024, 9, 9),
    ("ADY201m", "Khoa học dữ liệu với Python và SQL (AI, DS with Python & SQL)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2025, 10, 10),
    ("PDS301m", "Lập trình Python cho Khoa học dữ liệu ứng dụng (Python for ADS)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2025, 8, 8),
    ("DWP301c", "Thu thập và Tiền xử lý dữ liệu (Data Wrangling & Preprocessing)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2024, 7, 7),
    ("DAV301", "Trực quan hóa dữ liệu và Phân tích khám phá (Data Visualization & EDA)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2024, 7, 7),
    ("DWH301", "Kho dữ liệu và Trí tuệ doanh nghiệp (Data Warehousing & BI)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2024, 6, 6),
    ("BDM301", "Quản trị và Xử lý Dữ liệu lớn (Big Data Management & Processing)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2025, 6, 6),
    ("DPE301", "Kỹ thuật đường ống dữ liệu và Đám mây (Data Pipeline & Cloud)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Cơ sở dữ liệu & Kỹ thuật dữ liệu", 2025, 6, 6),
    # Học máy, Học sâu & Trí tuệ nhân tạo (9)
    ("AIL303m", "Học máy (Machine Learning)", "ĐH FPT · Bộ môn AI", "Học máy, Học sâu & Trí tuệ nhân tạo", 2025, 9, 9),
    ("DPL302m", "Học sâu (Deep Learning)", "ĐH FPT · Bộ môn AI", "Học máy, Học sâu & Trí tuệ nhân tạo", 2025, 8, 8),
    ("DMN301", "Khai phá dữ liệu (Data Mining)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Học máy, Học sâu & Trí tuệ nhân tạo", 2024, 7, 7),
    ("NLP301c", "Xử lý ngôn ngữ tự nhiên (Natural Language Processing)", "ĐH FPT · Bộ môn AI", "Học máy, Học sâu & Trí tuệ nhân tạo", 2025, 6, 6),
    ("CPV301", "Thị giác máy tính (Computer Vision)", "ĐH FPT · Bộ môn AI", "Học máy, Học sâu & Trí tuệ nhân tạo", 2025, 6, 6),
    ("DAT301m", "Phát triển ứng dụng AI với TensorFlow (AI Dev with TensorFlow)", "ĐH FPT · Bộ môn AI", "Học máy, Học sâu & Trí tuệ nhân tạo", 2025, 6, 6),
    ("REL301m", "Học tăng cường (Reinforcement Learning)", "ĐH FPT · Bộ môn AI", "Học máy, Học sâu & Trí tuệ nhân tạo", 2025, 5, 5),
    ("TSF301", "Phân tích và Dự báo chuỗi thời gian (Time Series Forecasting)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Học máy, Học sâu & Trí tuệ nhân tạo", 2025, 5, 5),
    ("MLO301", "Triển khai và Vận hành mô hình Học máy (MLOps)", "ĐH FPT · Bộ môn AI", "Học máy, Học sâu & Trí tuệ nhân tạo", 2026, 6, 6),
    # Dự án, Thực tập & Khởi nghiệp (5)
    ("DAP391m", "Dự án Khoa học dữ liệu và Trí tuệ nhân tạo (AI-DS Project)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Dự án, Thực tập & Khởi nghiệp", 2025, 6, 6),
    ("OJT202", "Học kỳ thực tập tại Doanh nghiệp (On-the-Job Training)", "ĐH FPT · Quan hệ Doanh nghiệp", "Dự án, Thực tập & Khởi nghiệp", 2024, 5, 5),
    ("EXE101", "Trải nghiệm Khởi nghiệp 1 (Experiential Entrepreneurship 1)", "ĐH FPT · Bộ môn Khởi nghiệp", "Dự án, Thực tập & Khởi nghiệp", 2024, 6, 6),
    ("EXE201", "Trải nghiệm Khởi nghiệp 2 (Experiential Entrepreneurship 2)", "ĐH FPT · Bộ môn Khởi nghiệp", "Dự án, Thực tập & Khởi nghiệp", 2024, 6, 6),
    ("ADS490", "Đồ án tốt nghiệp Khoa học dữ liệu ứng dụng (Capstone Project)", "ĐH FPT · Bộ môn Khoa học Dữ liệu", "Dự án, Thực tập & Khởi nghiệp", 2026, 5, 5),
    # Kỹ năng, Đạo đức & Lý luận chính trị (6)
    ("SSL101c", "Kỹ năng học tập Đại học (Academic Skills for University Success)", "ĐH FPT · Bộ môn Kỹ năng mềm", "Kỹ năng, Đạo đức & Lý luận chính trị", 2023, 8, 8),
    ("SSG104", "Kỹ năng giao tiếp và Làm việc nhóm (Communication & Teamwork)", "ĐH FPT · Bộ môn Kỹ năng mềm", "Kỹ năng, Đạo đức & Lý luận chính trị", 2023, 8, 8),
    ("ITE302c", "Đạo đức trong Công nghệ thông tin và Dữ liệu (Ethics in IT)", "ĐH FPT · Khoa CNTT", "Kỹ năng, Đạo đức & Lý luận chính trị", 2024, 7, 7),
    ("MLN111", "Triết học Mác – Lênin (Philosophy of Marxism – Leninism)", "ĐH FPT · Bộ môn Lý luận chính trị", "Kỹ năng, Đạo đức & Lý luận chính trị", 2023, 8, 8),
    ("MLN122", "Kinh tế chính trị Mác – Lênin (Political Economy)", "ĐH FPT · Bộ môn Lý luận chính trị", "Kỹ năng, Đạo đức & Lý luận chính trị", 2023, 8, 8),
    ("HCM202", "Tư tưởng Hồ Chí Minh & Lịch sử Đảng (HCM Ideology & VNR202)", "ĐH FPT · Bộ môn Lý luận chính trị", "Kỹ năng, Đạo đức & Lý luận chính trị", 2023, 8, 8),
]
assert len(SEED_BOOKS) == 43


def hash_password(password: str, iterations: int = 600_000) -> str:
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def _init_postgres_database(pg_url: str) -> None:
    import psycopg  # type: ignore[import-not-found]

    prod_env = os.environ.get("APP_ENV", "development").strip().lower() in {"production", "prod"}
    seed_demo = not prod_env and os.environ.get("SEED_DEMO_DATA", "true").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }

    ddl_statements = [
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('librarian', 'reader')),
            member_id TEXT,
            email TEXT,
            token_version INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP::TEXT
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS email_otps (
            id SERIAL PRIMARY KEY,
            email TEXT NOT NULL,
            purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
            code_hash TEXT NOT NULL,
            payload TEXT,
            expires_at BIGINT NOT NULL,
            created_at BIGINT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0
        )
        """,
        "CREATE INDEX IF NOT EXISTS idx_email_otps_lookup ON email_otps (email, purpose)",
        """
        CREATE TABLE IF NOT EXISTS otp_rate_limits (
            email TEXT NOT NULL,
            purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
            last_sent_at BIGINT NOT NULL,
            PRIMARY KEY (email, purpose)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS auth_rate_limits (
            bucket_key TEXT PRIMARY KEY,
            count INTEGER NOT NULL,
            window_start BIGINT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS books (
            book_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            total INTEGER NOT NULL CHECK(total >= 1),
            available INTEGER NOT NULL CHECK(available >= 0),
            is_deleted INTEGER NOT NULL DEFAULT 0 CHECK(is_deleted IN (0, 1))
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS members (
            member_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            contact TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0 CHECK(is_deleted IN (0, 1))
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS loans (
            loan_id TEXT PRIMARY KEY,
            book_id TEXT NOT NULL REFERENCES books(book_id),
            member_id TEXT NOT NULL REFERENCES members(member_id),
            borrow_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            renew_count INTEGER NOT NULL DEFAULT 0,
            fine INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL CHECK(status IN ('pending', 'active', 'returned', 'rejected')),
            last_reminded_at TEXT
        )
        """,
        "CREATE INDEX IF NOT EXISTS idx_books_deleted_category ON books (is_deleted, category)",
        "CREATE INDEX IF NOT EXISTS idx_loans_book_status ON loans (book_id, status)",
        "CREATE INDEX IF NOT EXISTS idx_loans_member_status ON loans (member_id, status)",
    ]

    conn = psycopg.connect(pg_url, autocommit=False, connect_timeout=15)
    try:
        # Serialize concurrent Vercel cold starts so DDL/seed never race.
        conn.execute("SELECT pg_advisory_xact_lock(72839104)")
        for stmt in ddl_statements:
            conn.execute(stmt)

        count_acc = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        if count_acc == 0:
            if prod_env:
                boot_user = os.environ.get("ADMIN_BOOTSTRAP_USERNAME", "").strip()
                boot_pass = os.environ.get("ADMIN_BOOTSTRAP_PASSWORD", "")
                boot_name = os.environ.get("ADMIN_BOOTSTRAP_FULL_NAME", "Quản trị viên Thư viện").strip()
                if not boot_user or len(boot_pass) < 12:
                    raise RuntimeError(
                        "APP_ENV=production yêu cầu cấu hình ADMIN_BOOTSTRAP_USERNAME và "
                        "ADMIN_BOOTSTRAP_PASSWORD (>= 12 ký tự) khi khởi tạo DB rỗng."
                    )
                conn.execute(
                    "INSERT INTO accounts (username, password_hash, full_name, role, member_id) "
                    "VALUES (%s, %s, %s, 'librarian', NULL) ON CONFLICT (username) DO NOTHING",
                    (boot_user, hash_password(boot_pass), boot_name or "Quản trị viên Thư viện"),
                )
            elif seed_demo:
                with conn.cursor() as cur:
                    cur.executemany(
                        "INSERT INTO accounts (username, password_hash, full_name, role, member_id) "
                        "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (username) DO NOTHING",
                        [
                            ("admin", hash_password("123456"), "Thủ thư Tùng", "librarian", None),
                            ("minh", hash_password("123456"), "Thủ thư Minh", "librarian", None),
                            ("khiem", hash_password("123456"), "Thủ thư Khiêm", "librarian", None),
                            ("docgia1", hash_password("123456"), "Nguyễn Hoàng Nam", "reader", "DG001"),
                        ],
                    )

        count_mem = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        if count_mem == 0 and seed_demo:
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO members (member_id, name, contact, is_deleted) "
                    "VALUES (%s, %s, %s, 0) ON CONFLICT (member_id) DO NOTHING",
                    [
                        ("DG001", "Nguyễn Hoàng Nam", "nam.nh@example.com"),
                        ("DG002", "Lê Thảo Vy", "vy.lt@example.com"),
                    ],
                )

        count_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        if count_books == 0:
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO books (book_id, title, author, category, year, total, available, is_deleted) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, 0) ON CONFLICT (book_id) DO NOTHING",
                    SEED_BOOKS,
                )

        conn.commit()
        print("[OK] Đã khởi tạo PostgreSQL database (DATABASE_URL)")
    finally:
        conn.close()


def init_database(db_path: Path | None = None) -> None:
    if db_path is None and not os.environ.get("DATABASE_PATH", "").strip():
        pg_url = os.environ.get("DATABASE_URL", "").strip()
        if pg_url.startswith(("postgres://", "postgresql://")):
            _init_postgres_database(pg_url)
            return
    target_path = db_path if db_path is not None else DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target_path)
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
                token_version INTEGER NOT NULL DEFAULT 0,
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

            CREATE TABLE IF NOT EXISTS otp_rate_limits (
                email TEXT NOT NULL,
                purpose TEXT NOT NULL CHECK(purpose IN ('register', 'login')),
                last_sent_at INTEGER NOT NULL,
                PRIMARY KEY (email, purpose)
            );

            CREATE TABLE IF NOT EXISTS auth_rate_limits (
                bucket_key TEXT PRIMARY KEY,
                count INTEGER NOT NULL,
                window_start INTEGER NOT NULL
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

            CREATE INDEX IF NOT EXISTS idx_books_deleted_category ON books (is_deleted, category);
            CREATE INDEX IF NOT EXISTS idx_loans_book_status ON loans (book_id, status);
            CREATE INDEX IF NOT EXISTS idx_loans_member_status ON loans (member_id, status);
            """
        )

        prod_env = os.environ.get("APP_ENV", "development").strip().lower() in {"production", "prod"}
        seed_demo = not prod_env and os.environ.get("SEED_DEMO_DATA", "true").strip().lower() not in {
            "0",
            "false",
            "no",
            "off",
        }

        # Seed tài khoản: tuyệt đối không seed tài khoản demo '123456' ở production
        count_acc = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        if count_acc == 0:
            if prod_env:
                boot_user = os.environ.get("ADMIN_BOOTSTRAP_USERNAME", "").strip()
                boot_pass = os.environ.get("ADMIN_BOOTSTRAP_PASSWORD", "")
                boot_name = os.environ.get("ADMIN_BOOTSTRAP_FULL_NAME", "Quản trị viên Thư viện").strip()
                if not boot_user or len(boot_pass) < 12:
                    raise RuntimeError(
                        "APP_ENV=production yêu cầu cấu hình ADMIN_BOOTSTRAP_USERNAME và "
                        "ADMIN_BOOTSTRAP_PASSWORD (>= 12 ký tự) khi khởi tạo DB rỗng."
                    )
                conn.execute(
                    "INSERT INTO accounts (username, password_hash, full_name, role, member_id) "
                    "VALUES (?, ?, ?, 'librarian', NULL)",
                    (boot_user, hash_password(boot_pass), boot_name or "Quản trị viên Thư viện"),
                )
            elif seed_demo:
                conn.executemany(
                    "INSERT INTO accounts (username, password_hash, full_name, role, member_id) VALUES (?, ?, ?, ?, ?)",
                    [
                        ("admin", hash_password("123456"), "Thủ thư Tùng", "librarian", None),
                        ("minh", hash_password("123456"), "Thủ thư Minh", "librarian", None),
                        ("khiem", hash_password("123456"), "Thủ thư Khiêm", "librarian", None),
                        ("docgia1", hash_password("123456"), "Nguyễn Hoàng Nam", "reader", "DG001"),
                    ],
                )

        # Seed bạn đọc mẫu nếu trống (chỉ môi trường non-production)
        count_mem = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        if count_mem == 0 and seed_demo:
            conn.executemany(
                "INSERT INTO members (member_id, name, contact, is_deleted) VALUES (?, ?, ?, 0)",
                [
                    ("DG001", "Nguyễn Hoàng Nam", "nam.nh@example.com"),
                    ("DG002", "Lê Thảo Vy", "vy.lt@example.com"),
                ],
            )

        # Seed sách mẫu nếu trống (43 môn học ngành Khoa học dữ liệu ứng dụng — ĐH FPT)
        count_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        if count_books == 0:
            conn.executemany(
                "INSERT INTO books (book_id, title, author, category, year, total, available, is_deleted) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
                SEED_BOOKS,
            )

        conn.commit()
        print(f"[OK] Đã khởi tạo database tại: {target_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
