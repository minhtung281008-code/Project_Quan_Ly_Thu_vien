"""Pydantic request and response schemas for Book endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class BookBase(BaseModel):
    """Shared book fields."""

    title: str = Field(..., min_length=1, max_length=255)
    author: str = Field(..., min_length=1, max_length=255)
    category: str = Field(..., min_length=1, max_length=120)
    year: int = Field(..., ge=1000, le=2100)
    total: int = Field(..., ge=1)


class BookCreate(BookBase):
    """Payload to create a new book."""

    book_id: str = Field(..., min_length=1, max_length=50)
    available: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_inventory(self) -> BookCreate:
        if self.available is not None and self.available > self.total:
            raise ValueError("Số bản khả dụng không được lớn hơn tổng số bản.")
        return self


class BookUpdate(BaseModel):
    """Payload to update an existing book."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    author: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=120)
    year: int | None = Field(default=None, ge=1000, le=2100)
    total: int | None = Field(default=None, ge=1)
    available: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_inventory(self) -> BookUpdate:
        if (
            self.total is not None
            and self.available is not None
            and self.available > self.total
        ):
            raise ValueError("Số bản khả dụng không được lớn hơn tổng số bản.")
        return self


class BookOut(BaseModel):
    """Serialized book representation returned by the API."""

    book_id: str
    title: str
    author: str
    category: str
    year: int
    total: int
    available: int
    is_deleted: bool


class BookActionResponse(BaseModel):
    """Response returned after soft-delete or restore actions."""

    message: str
    book: BookOut
