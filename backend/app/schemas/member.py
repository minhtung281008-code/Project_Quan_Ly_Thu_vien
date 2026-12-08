"""Pydantic request and response schemas for Member and Reader Loan endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

LoanStatus = Literal["pending", "active", "returned", "rejected"]


class MemberCreate(BaseModel):
    """Payload to create a new library member."""

    member_id: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    contact: str = Field(..., min_length=1, max_length=255)


class MemberUpdate(BaseModel):
    """Payload to update an existing library member."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    contact: str | None = Field(default=None, min_length=1, max_length=255)


class MemberOut(BaseModel):
    """Serialized library member returned by the API."""

    member_id: str
    name: str
    contact: str
    is_deleted: bool
    active_loans: int = 0


class MemberDeleteResponse(BaseModel):
    """Response returned after soft-deleting a member."""

    message: str
    member: MemberOut


class MemberLoanOut(BaseModel):
    """Serialized loan record enriched with book title, overdue days, and estimated fine."""

    loan_id: str
    book_id: str
    member_id: str
    borrow_date: str
    due_date: str
    return_date: str | None = None
    renew_count: int = 0
    fine: int = 0
    status: LoanStatus
    book_title: str | None = None
    member_name: str | None = None
    is_overdue: bool = False
    overdue_days: int = 0
    estimated_fine: int = 0


class LoanRequestPayload(BaseModel):
    """Payload for a reader to request borrowing a book."""

    book_id: str = Field(..., min_length=1, max_length=50)
