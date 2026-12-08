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
    """Payload to authenticate an existing user by username or email."""

    username: str = Field(..., min_length=1, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)


class RegisterOtpRequest(BaseModel):
    """Payload to start OTP-verified reader registration."""

    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=5, max_length=254)


class EmailRequest(BaseModel):
    """Payload carrying only an email address."""

    email: str = Field(..., min_length=5, max_length=254)


class OtpVerifyRequest(BaseModel):
    """Payload to confirm a six-digit OTP sent by email."""

    email: str = Field(..., min_length=5, max_length=254)
    otp: str = Field(..., min_length=6, max_length=6)


class OtpSentOut(BaseModel):
    """Response after an OTP has been issued."""

    message: str
    delivery: Literal["smtp", "console"]
    expires_in: int
    resend_after: int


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
