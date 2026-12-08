"""FastAPI router for Reader Portal loan endpoints (GET /api/loans/my, POST /api/loans/request)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..deps import SessionUser, require_user
from ..schemas.member import LoanRequestPayload, MemberLoanOut
from ..services import reader_loan_service

router = APIRouter(prefix="/api/loans", tags=["Reader Loans"])


def require_reader(user: SessionUser = Depends(require_user)) -> SessionUser:
    """FastAPI dependency requiring an authenticated reader account linked to a member_id."""
    if user.role != "reader" or not user.member_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ bạn đọc mới có quyền thực hiện thao tác này.",
        )
    return user


@router.get("/my", response_model=list[MemberLoanOut])
def get_my_loans(reader: SessionUser = Depends(require_reader)) -> list[MemberLoanOut]:
    """Return personal loan list for the authenticated reader."""
    assert reader.member_id is not None
    try:
        return reader_loan_service.list_my_loans(reader.member_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/request", response_model=MemberLoanOut, status_code=status.HTTP_201_CREATED)
def post_request_loan(
    payload: LoanRequestPayload,
    reader: SessionUser = Depends(require_reader),
) -> MemberLoanOut:
    """Create a pending borrow request for the authenticated reader."""
    assert reader.member_id is not None
    try:
        return reader_loan_service.request_loan(reader.member_id, payload.book_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
