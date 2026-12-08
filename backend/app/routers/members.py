"""FastAPI router for member CRUD, soft-delete, restore, and loan history (librarian only)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..deps import SessionUser, require_librarian
from ..schemas.member import (
    MemberCreate,
    MemberDeleteResponse,
    MemberLoanOut,
    MemberOut,
    MemberUpdate,
)
from ..services import member_service

router = APIRouter(prefix="/api/members", tags=["Members"])


@router.get("", response_model=list[MemberOut])
def get_members(
    q: str | None = Query(default=None, description="Từ khóa tìm kiếm theo mã, họ tên, liên hệ"),
    deleted: bool = Query(default=False, description="Xem bạn đọc trong thùng rác"),
    _librarian: SessionUser = Depends(require_librarian),
) -> list[MemberOut]:
    """List library members with search and trash filter (librarian only)."""
    return member_service.list_members(q=q, deleted=deleted)


@router.post("", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
def post_member(
    payload: MemberCreate,
    _librarian: SessionUser = Depends(require_librarian),
) -> MemberOut:
    """Create a new library member (librarian only)."""
    try:
        return member_service.create_member(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.put("/{member_id}", response_model=MemberOut)
def put_member(
    member_id: str,
    payload: MemberUpdate,
    _librarian: SessionUser = Depends(require_librarian),
) -> MemberOut:
    """Update an existing library member (librarian only)."""
    try:
        return member_service.update_member(member_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/{member_id}", response_model=MemberDeleteResponse)
def delete_member(
    member_id: str,
    _librarian: SessionUser = Depends(require_librarian),
) -> MemberDeleteResponse:
    """Soft-delete a member (librarian only; blocked if active loans exist)."""
    try:
        member = member_service.soft_delete_member(member_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MemberDeleteResponse(
        message=f"Đã chuyển bạn đọc '{member.member_id}' vào thùng rác.",
        member=member,
    )


@router.post("/{member_id}/restore", response_model=MemberOut)
def post_restore_member(
    member_id: str,
    _librarian: SessionUser = Depends(require_librarian),
) -> MemberOut:
    """Restore a soft-deleted member from trash (librarian only)."""
    try:
        return member_service.restore_member(member_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{member_id}/loans", response_model=list[MemberLoanOut])
def get_member_loans(
    member_id: str,
    _librarian: SessionUser = Depends(require_librarian),
) -> list[MemberLoanOut]:
    """Get loan history for a specific member (librarian only)."""
    try:
        return member_service.get_member_loans(member_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
