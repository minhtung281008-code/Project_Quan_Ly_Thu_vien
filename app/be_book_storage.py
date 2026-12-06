"""[BE - Tùng] Lưu trữ UTF-8 cho books.txt và accounts.txt (PBKDF2-SHA256)."""

from __future__ import annotations

import hashlib
import hmac
import os
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app import config
from app.models import BookRecord


def _atomic_write_text(path: Path, content: str) -> None:
    """Ghi tệp văn bản UTF-8 an toàn bằng tệp tạm rồi thay thế."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def hash_password(password: str, iterations: Optional[int] = None) -> str:
    """Tạo hash PBKDF2-SHA256 có salt ngẫu nhiên."""
    iters = iterations or config.PBKDF2_ITERATIONS
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), iters
    ).hex()
    return f"pbkdf2_sha256${iters}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Kiểm tra mật khẩu với chuỗi hash PBKDF2-SHA256."""
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual, expected)


def ensure_demo_accounts(path: Optional[Path] = None) -> None:
    """Tạo tài khoản demo đã hash nếu accounts.txt chưa tồn tại."""
    target = path or config.ACCOUNTS_PATH
    if target.exists():
        return
    lines = [
        f"admin|{hash_password('123456')}|Quản trị viên (Tùng)",
        f"thuthu|{hash_password('123456')}|Thủ thư (Khiêm)",
    ]
    _atomic_write_text(target, "\n".join(lines) + "\n")


def load_accounts(path: Optional[Path] = None) -> Dict[str, Tuple[str, str]]:
    """Đọc tài khoản từ accounts.txt -> {username: (password_hash, full_name)}."""
    target = path or config.ACCOUNTS_PATH
    if not target.exists():
        return {}
    accounts: Dict[str, Tuple[str, str]] = {}
    with target.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) < 2:
                raise ValueError(
                    f"Lỗi định dạng accounts.txt tại dòng {line_no}."
                )
            username = parts[0].strip()
            pw_hash = parts[1].strip()
            full_name = parts[2].strip() if len(parts) >= 3 else username
            accounts[username] = (pw_hash, full_name)
    return accounts


def load_books(path: Optional[Path] = None) -> List[BookRecord]:
    """Đọc danh sách sách từ books.txt (phân cách '|')."""
    target = path or config.BOOKS_PATH
    if not target.exists():
        return []
    books: List[BookRecord] = []
    with target.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) != 8:
                raise ValueError(
                    f"Lỗi định dạng books.txt tại dòng {line_no}: cần 8 cột."
                )
            books.append(
                BookRecord(
                    book_id=parts[0],
                    title=parts[1],
                    author=parts[2],
                    category=parts[3],
                    year=int(parts[4]),
                    total=int(parts[5]),
                    available=int(parts[6]),
                    is_deleted=int(parts[7]),
                )
            )
    return books


def save_books(books: List[BookRecord], path: Optional[Path] = None) -> None:
    """Ghi toàn bộ danh sách sách ra books.txt."""
    target = path or config.BOOKS_PATH
    lines = [
        "|".join(
            [
                b.book_id,
                b.title,
                b.author,
                b.category,
                str(b.year),
                str(b.total),
                str(b.available),
                str(b.is_deleted),
            ]
        )
        for b in books
    ]
    content = ("\n".join(lines) + "\n") if lines else ""
    _atomic_write_text(target, content)


def ensure_sample_books(path: Optional[Path] = None) -> None:
    """Khởi tạo dữ liệu sách mẫu nếu books.txt chưa tồn tại."""
    target = path or config.BOOKS_PATH
    if target.exists():
        return
    samples = [
        BookRecord(
            book_id="B001",
            title="Lập trình Python căn bản",
            author="Nguyễn Văn An",
            category="Công nghệ thông tin",
            year=2023,
            total=5,
            available=4,
            is_deleted=0,
        ),
        BookRecord(
            book_id="B002",
            title="Cấu trúc dữ liệu & Giải thuật",
            author="Trần Minh Tuấn",
            category="Công nghệ thông tin",
            year=2022,
            total=4,
            available=3,
            is_deleted=0,
        ),
        BookRecord(
            book_id="B003",
            title="Clean Code",
            author="Robert C. Martin",
            category="Kỹ năng phần mềm",
            year=2008,
            total=3,
            available=3,
            is_deleted=0,
        ),
        BookRecord(
            book_id="B004",
            title="Nhà giả kim",
            author="Paulo Coelho",
            category="Văn học",
            year=2019,
            total=6,
            available=6,
            is_deleted=0,
        ),
        BookRecord(
            book_id="B005",
            title="Đắc nhân tâm",
            author="Dale Carnegie",
            category="Kỹ năng sống",
            year=2020,
            total=4,
            available=4,
            is_deleted=0,
        ),
    ]
    save_books(samples, target)
