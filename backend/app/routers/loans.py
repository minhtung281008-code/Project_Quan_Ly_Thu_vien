"""FastAPI router for librarian loan management and shared renew endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status

from ..deps import SessionUser, require_librarian, require_user
from ..schemas.loan import LoanCreate, LoanOut, LoanReturnPayload
from ..services import loan_service

router = APIRouter(prefix="/api/loans", tags=["Loans"])


@router.get("", response_model=list[LoanOut])
def get_loans(
    status_filter: str = Query(
        default="all",
        alias="status",
        description="Lọc theo trạng thái: all, pending, active, overdue, returned",
    ),
    _librarian: SessionUser = Depends(require_librarian),
) -> list[LoanOut]:
    """List loans with optional status filter (librarian only)."""
    try:
        return loan_service.list_loans(status=status_filter)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("", response_model=LoanOut, status_code=status.HTTP_201_CREATED)
def post_loan(
    payload: LoanCreate,
    _librarian: SessionUser = Depends(require_librarian),
) -> LoanOut:
    """Create a direct active loan (librarian only)."""
    try:
        return loan_service.create_direct_loan(
            book_id=payload.book_id,
            member_id=payload.member_id,
            borrow_date=payload.borrow_date,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{loan_id}/approve", response_model=LoanOut)
def post_approve_loan(
    loan_id: str,
    _librarian: SessionUser = Depends(require_librarian),
) -> LoanOut:
    """Approve a pending loan request (librarian only)."""
    try:
        return loan_service.approve_loan(loan_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{loan_id}/reject", response_model=LoanOut)
def post_reject_loan(
    loan_id: str,
    _librarian: SessionUser = Depends(require_librarian),
) -> LoanOut:
    """Reject a pending loan request (librarian only)."""
    try:
        return loan_service.reject_loan(loan_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{loan_id}/renew", response_model=LoanOut)
def post_renew_loan(
    loan_id: str,
    user: SessionUser = Depends(require_user),
) -> LoanOut:
    """Renew an active, non-overdue loan (+7 days, max 1x; librarian or owning reader)."""
    try:
        return loan_service.renew_loan(
            loan_id=loan_id,
            requester_role=user.role,
            requester_member_id=user.member_id,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{loan_id}/return", response_model=LoanOut)
def post_return_loan(
    loan_id: str,
    payload: LoanReturnPayload | None = Body(default=None),
    _librarian: SessionUser = Depends(require_librarian),
) -> LoanOut:
    """Return an active loan and calculate overdue fine (librarian only)."""
    try:
        return loan_service.return_loan(
            loan_id=loan_id,
            return_date=payload.return_date if payload is not None else None,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
