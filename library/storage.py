import json
import pickle
import tempfile
from dataclasses import asdict
from pathlib import Path

from library.models import Book, Loan, Reader


class DataFileError(ValueError):
    pass


def _seed_data() -> tuple[list[Book], list[Reader], list[Loan]]:
    return (
        [
            Book("B001", "Dế Mèn Phiêu Lưu Ký", "Tô Hoài", "Văn học", 1941, 4),
            Book("B002", "Nhập môn Python", "Nguyễn An", "Công nghệ", 2024, 3),
            Book("B003", "Nhà giả kim", "Paulo Coelho", "Tiểu thuyết", 1988, 2),
        ],
        [
            Reader("R001", "Nguyễn Minh Anh", "minhanh@example.com"),
            Reader("R002", "Trần Gia Bảo", "giabao@example.com"),
        ],
        [],
    )


def _serialize(
    books: list[Book], readers: list[Reader], loans: list[Loan]
) -> dict[str, list[dict[str, object]]]:
    return {
        "books": [asdict(book) for book in books],
        "readers": [asdict(reader) for reader in readers],
        "loans": [asdict(loan) for loan in loans],
    }


def _deserialize(
    payload: object,
) -> tuple[list[Book], list[Reader], list[Loan]]:
    if not isinstance(payload, dict):
        raise ValueError("the top-level value must be an object")

    books = payload.get("books")
    readers = payload.get("readers")
    loans = payload.get("loans")
    if not all(isinstance(records, list) for records in (books, readers, loans)):
        raise ValueError("books, readers, and loans must be lists")

    return (
        [Book(**record) for record in books],
        [Reader(**record) for record in readers],
        [Loan(**record) for record in loans],
    )


def _write_text(path: Path, payload: dict[str, list[dict[str, object]]]) -> None:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".library-text-",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(payload, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.write("\n")
        temporary_path.replace(path)
    except OSError as error:
        raise DataFileError(f"Unable to write data file {path}: {error}") from error
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _write_binary(path: Path, payload: dict[str, list[dict[str, object]]]) -> None:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=".library-binary-",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            pickle.dump(payload, temporary_file, protocol=pickle.HIGHEST_PROTOCOL)
        temporary_path.replace(path)
    except OSError as error:
        raise DataFileError(f"Unable to write data file {path}: {error}") from error
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def save_data(
    data_dir: Path,
    books: list[Book],
    readers: list[Reader],
    loans: list[Loan],
) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    payload = _serialize(books, readers, loans)
    _write_text(data_dir / "library.txt", payload)
    _write_binary(data_dir / "library.dat", payload)


def _load_binary(path: Path) -> tuple[list[Book], list[Reader], list[Loan]]:
    try:
        with path.open("rb") as binary_file:
            payload = pickle.load(binary_file)
        return _deserialize(payload)
    except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ImportError, IndexError, TypeError, ValueError) as error:
        raise DataFileError(f"Unable to read data file {path}: {error}") from error


def load_data(data_dir: Path) -> tuple[list[Book], list[Reader], list[Loan]]:
    text_path = data_dir / "library.txt"
    binary_path = data_dir / "library.dat"

    if text_path.exists():
        try:
            with text_path.open("r", encoding="utf-8") as text_file:
                payload = json.load(text_file)
            records = _deserialize(payload)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as error:
            raise DataFileError(f"Unable to read data file {text_path}: {error}") from error

        if not binary_path.exists():
            save_data(data_dir, *records)
        return records

    if binary_path.exists():
        records = _load_binary(binary_path)
        save_data(data_dir, *records)
        return records

    records = _seed_data()
    save_data(data_dir, *records)
    return records
