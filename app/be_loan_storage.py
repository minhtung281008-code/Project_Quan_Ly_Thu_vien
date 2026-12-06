"""[BE - Minh] Lưu trữ nhị phân loans.dat (pickle cục bộ) và dữ liệu mẫu."""

from __future__ import annotations

import os
import pickle
import tempfile
from datetime import date, timedelta
from pathlib import Path
from typing import List, Optional

from app import config
from app.models import LoanRecord


def load_loans(path: Optional[Path] = None) -> List[LoanRecord]:
    """Đọc danh sách phiếu mượn từ loans.dat do ứng dụng cục bộ tạo."""
    target = path or config.LOANS_PATH
    if not target.exists() or target.stat().st_size == 0:
        return []
    try:
        with target.open("rb") as fh:
            raw_items = pickle.load(fh)
    except (pickle.UnpicklingError, EOFError, ValueError) as exc:
        raise ValueError(f"Tệp dữ liệu nhị phân loans.dat bị hỏng: {exc}") from exc

    if not isinstance(raw_items, list):
        raise ValueError("Cấu trúc dữ liệu trong loans.dat không hợp lệ.")

    records: List[LoanRecord] = []
    for item in raw_items:
        if isinstance(item, LoanRecord):
            records.append(item)
        elif isinstance(item, dict):
            records.append(LoanRecord(**item))
        else:
            raise ValueError("Phát hiện bản ghi phiếu mượn không hợp lệ trong loans.dat.")
    return records


def save_loans(loans: List[LoanRecord], path: Optional[Path] = None) -> None:
    """Ghi danh sách phiếu mượn ra loans.dat an toàn bằng tệp tạm."""
    target = path or config.LOANS_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=f".{target.name}.", suffix=".tmp"
    )
    try:
        payload = [loan.model_dump() for loan in loans]
        with os.fdopen(fd, "wb") as fh:
            pickle.dump(payload, fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def ensure_sample_loans(path: Optional[Path] = None) -> None:
    """Tạo 2 phiếu mượn mẫu nếu loans.dat chưa tồn tại (1 đang mượn, 1 quá hạn)."""
    target = path or config.LOANS_PATH
    if target.exists():
        return
    today = date.today()
    borrow_1 = today - timedelta(days=3)
    due_1 = borrow_1 + timedelta(days=config.LOAN_DAYS)

    borrow_2 = today - timedelta(days=18)
    due_2 = borrow_2 + timedelta(days=config.LOAN_DAYS)

    samples = [
        LoanRecord(
            loan_id="PM001",
            book_id="B001",
            book_title="Lập trình Python căn bản",
            reader_name="SV001 - Nguyễn Hoàng Nam",
            borrow_date=borrow_1.isoformat(),
            due_date=due_1.isoformat(),
            return_date=None,
            fine=0,
        ),
        LoanRecord(
            loan_id="PM002",
            book_id="B002",
            book_title="Cấu trúc dữ liệu & Giải thuật",
            reader_name="SV002 - Lê Thảo Vy",
            borrow_date=borrow_2.isoformat(),
            due_date=due_2.isoformat(),
            return_date=None,
            fine=0,
        ),
    ]
    save_loans(samples, target)
