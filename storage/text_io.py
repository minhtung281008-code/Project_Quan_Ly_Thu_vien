import os
import shutil
import tempfile
from pathlib import Path


def read_records(path: str) -> list[tuple[int, list[str]]]:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.touch(exist_ok=True)

    records = []
    with file_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            record = line.rstrip("\r\n")
            if not record.strip():
                continue
            records.append((line_number, record.split("|")))
    return records


def write_records(path: str, rows: list[list[str]]) -> None:
    for row in rows:
        if not row or (len(row) == 1 and not row[0].strip()):
            raise ValueError("Bản ghi phải có ít nhất một trường.")
        if any("|" in value or "\n" in value or "\r" in value for value in row):
            raise ValueError("Trường dữ liệu không được chứa dấu phân cách hoặc xuống dòng.")

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            for row in rows:
                temporary_file.write("|".join(row) + "\n")
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def backup_corrupt(path: str) -> str:
    source = Path(path)
    backup_path = Path(str(source) + ".bak")
    shutil.copy2(source, backup_path)
    return str(backup_path)
