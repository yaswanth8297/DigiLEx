"""Pydantic schemas for authentication and user profile endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

LanguageCode = Literal["en", "te"]
TextSizeLevel = Literal["normal", "large", "xlarge"]


class RegisterRequest(BaseModel):
    """Payload to register a new user account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    language: LanguageCode = "en"
    text_size: TextSizeLevel = "normal"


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
