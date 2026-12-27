"""FastAPI router for book catalog, CRUD, soft-delete, and restore endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..deps import SessionUser, get_current_user_optional, require_librarian
from ..schemas.book import BookActionResponse, BookCreate, BookOut, BookUpdate
from ..services import book_service

router = APIRouter(prefix="/api/books", tags=["Books"])


@router.get("", response_model=list[BookOut])
def get_books(
    q: str | None = Query(default=None, description="Từ khóa tìm kiếm theo mã, tên, tác giả, thể loại"),
    category: str | None = Query(default=None, description="Lọc theo thể loại"),
    only_available: bool = Query(default=False, description="Chỉ lấy sách còn bản khả dụng"),
    sort_by: str = Query(default="book_id", description="Cột sắp xếp"),
    order: str = Query(default="asc", description="Thứ tự sắp xếp (asc/desc)"),
    deleted: bool = Query(default=False, description="Xem sách trong thùng rác"),
    current_user: SessionUser | None = Depends(get_current_user_optional),
) -> list[BookOut]:
    """List books with search, filter, sort, and librarian-only trash view."""
    if deleted and (current_user is None or current_user.role != "librarian"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ thủ thư mới có quyền xem thùng rác sách.",
        )
    try:
        return book_service.list_books(
            q=q,
            category=category,
            only_available=only_available,
            sort_by=sort_by,
            order=order,
            deleted=deleted,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{book_id}", response_model=BookOut)
def get_book_detail(
    book_id: str,
    current_user: SessionUser | None = Depends(get_current_user_optional),
) -> BookOut:
    """Fetch a single book by its book_id (soft-deleted books hidden from non-librarians)."""
    try:
        book = book_service.get_book(book_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if book.is_deleted and (current_user is None or current_user.role != "librarian"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy sách với mã '{book_id}'.",
        )
    return book


@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def post_book(
    payload: BookCreate,
    _librarian: SessionUser = Depends(require_librarian),
) -> BookOut:
    """Create a new book (librarian only)."""
    try:
        return book_service.create_book(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.put("/{book_id}", response_model=BookOut)
def put_book(
    book_id: str,
    payload: BookUpdate,
    _librarian: SessionUser = Depends(require_librarian),
) -> BookOut:
    """Update book information (librarian only)."""
    try:
        return book_service.update_book(book_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/{book_id}", response_model=BookActionResponse)
def delete_book(
    book_id: str,
    _librarian: SessionUser = Depends(require_librarian),
) -> BookActionResponse:
    """Soft-delete a book (librarian only; blocked if active loan exists)."""
    try:
        book = book_service.soft_delete_book(book_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return BookActionResponse(message=f"Đã chuyển sách '{book.book_id}' vào thùng rác.", book=book)


@router.post("/{book_id}/restore", response_model=BookActionResponse)
def post_restore_book(
    book_id: str,
    _librarian: SessionUser = Depends(require_librarian),
) -> BookActionResponse:
    """Restore a soft-deleted book from trash (librarian only)."""
    try:
        book = book_service.restore_book(book_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return BookActionResponse(message=f"Đã khôi phục sách '{book.book_id}'.", book=book)
