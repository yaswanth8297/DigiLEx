"""Pydantic schemas for authentication, roles, lawyer signup, and profile endpoints."""

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

LanguageCode = Literal["en", "te"]
TextSizeLevel = Literal["normal", "large", "xlarge"]
UserRole = Literal["citizen", "lawyer", "admin"]
UserStatus = Literal["active", "suspended"]
LawyerVerificationStatus = Literal["pending", "verified", "rejected"]

_ENROLMENT_NO_RE = re.compile(r"^[A-Za-z0-9/\-]{3,64}$")


def _clean_string_list(values: list[str]) -> list[str]:
    cleaned: list[str] = []
    for item in values:
        text = str(item).strip()
        if text and text not in cleaned:
            cleaned.append(text[:100])
    return cleaned[:20]


class RegisterRequest(BaseModel):
    """Payload to register a new citizen account (ignores any supplied role)."""

    model_config = ConfigDict(extra="ignore")

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    language: LanguageCode = "en"
    text_size: TextSizeLevel = "normal"


class LawyerRegisterRequest(BaseModel):
    """Payload to register a lawyer account starting in pending verification (L1)."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    enrolment_no: str = Field(min_length=3, max_length=64)
    state_bar_council: str = Field(min_length=2, max_length=128)
    practice_areas: list[str] = Field(default_factory=list)
    courts: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    language: LanguageCode = "en"
    text_size: TextSizeLevel = "normal"

    @field_validator("enrolment_no")
    @classmethod
    def validate_enrolment_no(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not _ENROLMENT_NO_RE.fullmatch(normalized):
            raise ValueError(
                "Enrolment number must be 3-64 characters using only letters, digits, '/' or '-'"
            )
        return normalized

    @field_validator("full_name", "state_bar_council")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 characters")
        return cleaned

    @field_validator("practice_areas", "courts", "languages")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_string_list(value)


class LoginRequest(BaseModel):
    """Payload to authenticate with email and password."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Payload to exchange a refresh token for new tokens."""

    refresh_token: str = Field(min_length=1)


class UserResponse(BaseModel):
    """Public profile representation returned to the authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    role: UserRole = "citizen"
    status: UserStatus = "active"
    verification_status: LawyerVerificationStatus | None = None
    language: LanguageCode
    text_size: TextSizeLevel
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """Editable user profile preferences."""

    language: LanguageCode | None = None
    text_size: TextSizeLevel | None = None


class TokenResponse(BaseModel):
    """JWT access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class AuthResponse(TokenResponse):
    """Authentication response including the user profile."""

    user: UserResponse


class ForgotPasswordRequest(BaseModel):
    """Payload to request a 6-digit password reset code via email."""

    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    """Generic response returned regardless of whether the email exists."""

    message: str


class ResetPasswordRequest(BaseModel):
    """Payload to reset a user password using a 6-digit email code."""

    email: EmailStr
    code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("code")
    @classmethod
    def validate_code_digits(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.isdigit() or len(cleaned) != 6:
            raise ValueError("Reset code must be exactly 6 digits")
        return cleaned


class ResetPasswordResponse(BaseModel):
    """Confirmation message returned after a password reset succeeds."""

    message: str
