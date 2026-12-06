"""Ứng dụng FastAPI chính cho Website Quản lý Thư viện LibraFlow."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.be_auth import (
    authenticate_user,
    create_session_token,
    verify_session_token,
)
from app.be_book_query import (
    restore_book,
    search_and_sort_books,
    soft_delete_book,
)
from app.be_book_storage import ensure_demo_accounts, ensure_sample_books
from app.be_books import create_book, update_book
from app.be_loan_storage import ensure_sample_loans
from app.be_loans import (
    borrow_book,
    compute_stats,
    list_loans_enriched,
    return_book,
)
from app.config import (
    SESSION_COOKIE_NAME,
    SESSION_TTL_SECONDS,
    STATIC_DIR,
)
from app.models import (
    AccountInfo,
    BookCreate,
    BookRecord,
    BookUpdate,
    LoanCreate,
    LoanRecord,
    LoanReturnRequest,
    LoginRequest,
)


def init_demo_data() -> None:
    ensure_demo_accounts()
    ensure_sample_books()
    ensure_sample_loans()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_demo_data()
    yield


app = FastAPI(
    title="LibraFlow — Quản lý Thư viện",
    version="1.0.0",
    lifespan=lifespan,
)


def require_user(request: Request) -> AccountInfo:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    account = verify_session_token(token)
    if not account:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vui lòng đăng nhập để tiếp tục.",
        )
    return account


@app.get("/api/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login", response_model=AccountInfo)
def login(payload: LoginRequest, response: Response) -> AccountInfo:
    account = authenticate_user(payload.username, payload.password)
    if not account:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tên đăng nhập hoặc mật khẩu không đúng.",
        )
    token = create_session_token(account)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=SESSION_TTL_SECONDS,
    )
    return account


@app.post("/api/auth/logout")
def logout(response: Response) -> Dict[str, str]:
    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"message": "Đã đăng xuất thành công."}


@app.get("/api/auth/me", response_model=AccountInfo)
def me(account: AccountInfo = Depends(require_user)) -> AccountInfo:
    return account


@app.get("/api/books", response_model=List[BookRecord])
def api_list_books(
    q: str = "",
    sort_by: str = "title",
    order: str = "asc",
    deleted: bool = False,
    _account: AccountInfo = Depends(require_user),
) -> List[BookRecord]:
    return search_and_sort_books(q=q, sort_by=sort_by, order=order, deleted=deleted)


@app.post(
    "/api/books",
    response_model=BookRecord,
    status_code=status.HTTP_201_CREATED,
)
def api_create_book(
    payload: BookCreate,
    _account: AccountInfo = Depends(require_user),
) -> BookRecord:
    try:
        return create_book(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.put("/api/books/{book_id}", response_model=BookRecord)
def api_update_book(
    book_id: str,
    payload: BookUpdate,
    _account: AccountInfo = Depends(require_user),
) -> BookRecord:
    try:
        return update_book(book_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.delete("/api/books/{book_id}", response_model=BookRecord)
def api_soft_delete_book(
    book_id: str,
    _account: AccountInfo = Depends(require_user),
) -> BookRecord:
    try:
        return soft_delete_book(book_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.post("/api/books/{book_id}/restore", response_model=BookRecord)
def api_restore_book(
    book_id: str,
    _account: AccountInfo = Depends(require_user),
) -> BookRecord:
    try:
        return restore_book(book_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/api/loans")
def api_list_loans(
    loan_status: str = "all",
    _account: AccountInfo = Depends(require_user),
) -> List[Dict[str, Any]]:
    return list_loans_enriched(status=loan_status)


@app.post(
    "/api/loans",
    response_model=LoanRecord,
    status_code=status.HTTP_201_CREATED,
)
def api_borrow_book(
    payload: LoanCreate,
    _account: AccountInfo = Depends(require_user),
) -> LoanRecord:
    try:
        return borrow_book(payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.post("/api/loans/{loan_id}/return", response_model=LoanRecord)
def api_return_book(
    loan_id: str,
    payload: LoanReturnRequest | None = None,
    _account: AccountInfo = Depends(require_user),
) -> LoanRecord:
    try:
        return_date_str = payload.return_date if payload else None
        return return_book(loan_id, return_date_str=return_date_str)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/api/stats")
def api_stats(
    _account: AccountInfo = Depends(require_user),
) -> Dict[str, Any]:
    return compute_stats()


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))
