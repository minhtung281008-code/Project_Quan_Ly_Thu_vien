from pathlib import Path

from auth import _parse_password_hash, hash_password
from config import ACCOUNTS_PATH
from models import Account
from storage.text_io import read_records, write_records


def load_accounts(path: str = ACCOUNTS_PATH) -> tuple[list[Account], list[str]]:
    account_path = Path(path)
    if not account_path.exists():
        accounts = [Account("admin", hash_password("admin123"))]
        save_accounts(accounts, path)
        return accounts, []

    accounts = []
    warnings = []
    for line_number, fields in read_records(path):
        if len(fields) != 2 or not fields[0].strip() or _parse_password_hash(fields[1]) is None:
            warnings.append(f"Dòng {line_number}: bản ghi tài khoản không hợp lệ.")
            continue
        accounts.append(Account(fields[0].strip(), fields[1]))
    return accounts, warnings


def save_accounts(accounts: list[Account], path: str = ACCOUNTS_PATH) -> None:
    rows = []
    for account in accounts:
        if not account.username.strip() or _parse_password_hash(account.password_hash) is None:
            raise ValueError("Tài khoản hoặc hash mật khẩu không hợp lệ.")
        rows.append([account.username, account.password_hash])
    write_records(path, rows)
