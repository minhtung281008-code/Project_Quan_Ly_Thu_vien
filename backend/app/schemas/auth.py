"""Pydantic request and response schemas for Authentication endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

UserRole = Literal["librarian", "reader"]


class RegisterRequest(BaseModel):
    """Payload to register a new reader account."""

    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=120)
    contact: str = Field(..., min_length=1, max_length=255)


class LoginRequest(BaseModel):
    """Payload to authenticate an existing user."""

    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class AuthUserOut(BaseModel):
    """Serialized authenticated user returned by auth endpoints."""

    id: int
    username: str
    full_name: str
    role: UserRole
    member_id: str | None = None
    created_at: str | None = None


class AuthMessageResponse(BaseModel):
    """Generic message response for auth actions such as logout."""

    message: str
