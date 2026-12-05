from dataclasses import dataclass, field
from datetime import date


@dataclass
class Book:
    book_id: str
    title: str
    author: str
    category: str
    year: int
    total: int
    available: int
    is_deleted: int = 0


@dataclass
class Member:
    member_id: str
    name: str
    contact: str
    is_deleted: int = 0


@dataclass
class Loan:
    loan_id: str
    book_id: str
    member_id: str
    borrow_date: date
    due_date: date
    return_date: date | None = None


@dataclass
class Account:
    username: str
    password_hash: str


@dataclass
class AppState:
    books: list[Book] = field(default_factory=list)
    members: list[Member] = field(default_factory=list)
    loans: list[Loan] = field(default_factory=list)
    accounts: list[Account] = field(default_factory=list)
