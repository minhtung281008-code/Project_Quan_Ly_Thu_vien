from config import BOOKS_PATH
from models import Book
from storage.text_io import read_records, write_records


def load_books(path: str = BOOKS_PATH) -> tuple[list[Book], list[str]]:
    books: list[Book] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()

    for line_number, fields in read_records(path):
        if len(fields) != 8:
            warnings.append(f"Dòng {line_number}: bản ghi sách không đủ hoặc thừa trường.")
            continue

        book_id = fields[0].strip()
        title = fields[1].strip()
        author = fields[2].strip()
        category = fields[3].strip()
        if not book_id or not title or not author or not category:
            warnings.append(f"Dòng {line_number}: bản ghi sách thiếu thông tin bắt buộc.")
            continue

        try:
            year = int(fields[4].strip())
            total = int(fields[5].strip())
            available = int(fields[6].strip())
            is_deleted = int(fields[7].strip())
        except ValueError:
            warnings.append(f"Dòng {line_number}: bản ghi sách có giá trị số không hợp lệ.")
            continue

        if total < 0 or available < 0 or available > total or is_deleted not in (0, 1):
            warnings.append(f"Dòng {line_number}: bản ghi sách có số lượng hoặc trạng thái không hợp lệ.")
            continue

        if book_id in seen_ids:
            warnings.append(f"Dòng {line_number}: mã sách '{book_id}' bị trùng.")
            continue

        seen_ids.add(book_id)
        books.append(
            Book(
                book_id=book_id,
                title=title,
                author=author,
                category=category,
                year=year,
                total=total,
                available=available,
                is_deleted=is_deleted,
            )
        )

    return books, warnings


def save_books(books: list[Book], path: str = BOOKS_PATH) -> None:
    rows: list[list[str]] = []
    seen_ids: set[str] = set()
    for book in books:
        book_id = book.book_id.strip()
        title = book.title.strip()
        author = book.author.strip()
        category = book.category.strip()
        if not book_id or not title or not author or not category:
            raise ValueError("Thông tin sách không được để trống.")
        if book_id in seen_ids:
            raise ValueError(f"Mã sách '{book_id}' bị trùng.")
        if book.total < 0 or book.available < 0 or book.available > book.total:
            raise ValueError("Số lượng sách không hợp lệ.")
        if book.is_deleted not in (0, 1):
            raise ValueError("Trạng thái xóa mềm của sách phải là 0 hoặc 1.")

        seen_ids.add(book_id)
        rows.append(
            [
                book_id,
                title,
                author,
                category,
                str(book.year),
                str(book.total),
                str(book.available),
                str(book.is_deleted),
            ]
        )

    write_records(path, rows)
