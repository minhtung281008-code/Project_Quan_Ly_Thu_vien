"""Pydantic schemas và kiểm tra dữ liệu đầu vào cho LibraFlow."""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, field_validator


def _clean_text(value: str, field_name: str, allow_pipe: bool = False) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} không được để trống.")
    if "\r" in cleaned or "\n" in cleaned:
        raise ValueError(f"{field_name} không được chứa ký tự xuống dòng.")
    if not allow_pipe and "|" in cleaned:
        raise ValueError(f"{field_name} không được chứa ký tự '|'.")
    return cleaned


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        return _clean_text(v, "Tên đăng nhập")


class AccountInfo(BaseModel):
    username: str
    full_name: str


class BookRecord(BaseModel):
    book_id: str
    title: str
    author: str
    category: str
    year: int
    total: int
    available: int
    is_deleted: int = 0


class BookCreate(BaseModel):
    book_id: str = Field(..., min_length=1, max_length=32)
    title: str = Field(..., min_length=1, max_length=150)
    author: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=1, max_length=60)
    year: int = Field(..., ge=1900, le=2100)
    total: int = Field(..., ge=1, le=10000)

    @field_validator("book_id")
    @classmethod
    def validate_book_id(cls, v: str) -> str:
        return _clean_text(v, "Mã sách").upper()

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        return _clean_text(v, "Tên sách")

    @field_validator("author")
    @classmethod
    def validate_author(cls, v: str) -> str:
        return _clean_text(v, "Tác giả")

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        return _clean_text(v, "Thể loại")


class BookUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    author: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=1, max_length=60)
    year: int = Field(..., ge=1900, le=2100)
    total: int = Field(..., ge=1, le=10000)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        return _clean_text(v, "Tên sách")

    @field_validator("author")
    @classmethod
    def validate_author(cls, v: str) -> str:
        return _clean_text(v, "Tác giả")

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        return _clean_text(v, "Thể loại")


class LoanRecord(BaseModel):
    loan_id: str
    book_id: str
    book_title: str
    reader_name: str
    borrow_date: str
    due_date: str
    return_date: Optional[str] = None
    fine: int = 0


class LoanCreate(BaseModel):
    book_id: str = Field(..., min_length=1, max_length=32)
    reader_name: str = Field(..., min_length=1, max_length=100)
    borrow_date: Optional[str] = None

    @field_validator("book_id")
    @classmethod
    def validate_book_id(cls, v: str) -> str:
        return _clean_text(v, "Mã sách").upper()

    @field_validator("reader_name")
    @classmethod
    def validate_reader_name(cls, v: str) -> str:
        return _clean_text(v, "Tên/Mã độc giả")

    @field_validator("borrow_date")
    @classmethod
    def validate_borrow_date(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        date.fromisoformat(v.strip())
        return v.strip()


class LoanReturnRequest(BaseModel):
    return_date: Optional[str] = None

    @field_validator("return_date")
    @classmethod
    def validate_return_date(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        date.fromisoformat(v.strip())
        return v.strip()
