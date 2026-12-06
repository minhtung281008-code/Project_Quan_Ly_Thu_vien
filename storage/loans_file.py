import os
import pickle
import tempfile
from datetime import date
from pathlib import Path

from config import LOANS_PATH
from models import Loan
from storage.text_io import backup_corrupt


def _is_valid_loan(item: object) -> bool:
    if not isinstance(item, Loan):
        return False
    if not isinstance(item.loan_id, str) or not item.loan_id.strip():
        return False
    if not isinstance(item.book_id, str) or not item.book_id.strip():
        return False
    if not isinstance(item.member_id, str) or not item.member_id.strip():
        return False
    if not isinstance(item.borrow_date, date) or not isinstance(item.due_date, date):
        return False
    if item.return_date is not None and not isinstance(item.return_date, date):
        return False
    return True


def load_loans(path: str = LOANS_PATH) -> tuple[list[Loan], list[str]]:
    file_path = Path(path)
    if not file_path.exists():
        return [], []

    try:
        with file_path.open("rb") as file:
            data = pickle.load(file)
    except (pickle.UnpicklingError, EOFError, AttributeError, ValueError, TypeError):
        backup_path = backup_corrupt(path)
        return [], [f"Tệp phiếu mượn bị hỏng và đã được sao lưu tại: {backup_path}"]

    if not isinstance(data, list) or not all(_is_valid_loan(item) for item in data):
        backup_path = backup_corrupt(path)
        return [], [f"Dữ liệu phiếu mượn không hợp lệ và đã được sao lưu tại: {backup_path}"]

    return data, []


def save_loans(loans: list[Loan], path: str = LOANS_PATH) -> None:
    if not all(_is_valid_loan(item) for item in loans):
        raise ValueError("Danh sách phiếu mượn chứa bản ghi không hợp lệ.")

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            pickle.dump(loans, temporary_file)
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
