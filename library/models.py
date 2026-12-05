from dataclasses import dataclass


@dataclass
class Book:
    id: str
    title: str
    author: str
    category: str
    year: int
    quantity: int
    is_deleted: bool = False


@dataclass
class Reader:
    id: str
    full_name: str
    email: str
    is_deleted: bool = False


@dataclass
class Loan:
    id: str
    book_id: str
    reader_id: str
    borrowed_at: str
    due_at: str
    returned_at: str | None = None
