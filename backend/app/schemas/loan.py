"""Pydantic request and response schemas for Loans, Stats, and Reports endpoints."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

LoanStatus = Literal["pending", "active", "returned", "rejected"]
LoanDisplayStatus = Literal["pending", "active", "overdue", "returned", "rejected"]
LoanFilterStatus = Literal["all", "pending", "active", "overdue", "returned"]


class LoanCreate(BaseModel):
    """Payload for librarian direct loan creation."""

    book_id: str = Field(..., min_length=1, max_length=50)
    member_id: str = Field(..., min_length=1, max_length=50)
    borrow_date: date | None = None


class LoanReturnPayload(BaseModel):
    """Optional payload when returning a book (defaults to today)."""

    return_date: date | None = None


class LoanOut(BaseModel):
    """Serialized loan representation enriched with book, member, and overdue info."""

    loan_id: str
    book_id: str
    member_id: str
    borrow_date: str
    due_date: str
    return_date: str | None = None
    renew_count: int = 0
    fine: int = 0
    status: LoanStatus
    display_status: LoanDisplayStatus
    book_title: str | None = None
    member_name: str | None = None
    is_overdue: bool = False
    overdue_days: int = 0
    estimated_fine: int = 0


class StatsDailyPoint(BaseModel):
    """Single day borrow/return trend point for dashboard chart."""

    date: str
    borrowed: int
    returned: int


class StatsCategoryPoint(BaseModel):
    """Book count and availability grouped by category."""

    category: str
    count: int
    available: int = 0


class DashboardStats(BaseModel):
    """Dashboard KPI summary and chart datasets matching frontend DashboardStats."""

    total_books: int
    total_copies: int
    available_copies: int
    total_members: int
    active_loans: int
    pending_loans: int
    overdue_loans: int
    collected_fine: int
    estimated_fine: int
    daily_trends: list[StatsDailyPoint]
    categories: list[StatsCategoryPoint]


class SnapshotResponse(BaseModel):
    """Response returned after exporting data/books.txt and data/loans.dat."""

    message: str
    books_file: str
    loans_file: str
    files: list[str]
