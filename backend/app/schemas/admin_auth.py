"""Pydantic schemas for admin authentication, 2FA setup, and recovery codes (R3)."""

from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class AdminLoginRequest(BaseModel):
    """Initial password-based login request for admins."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AdminPreAuthResponse(BaseModel):
    """Short-lived pre-auth token returned after verifying an admin's password."""

    pre_auth_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    must_change_password: bool
    totp_enabled: bool


class AdminChangePasswordRequest(BaseModel):
    """Payload to change an admin's password (enforces >= 12 chars)."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class AdminChangePasswordResponse(BaseModel):
    """Response confirming password change and refreshing pre-auth / pwd_at timestamp."""

    status: Literal["ok"] = "ok"
    pre_auth_token: str | None = None
    admin_access_token: str | None = None


class AdminTotpSetupResponse(BaseModel):
    """Provisioning URI and base64 PNG QR image for authenticator setup."""

    provisioning_uri: str
    qr_code_data_url: str


class AdminTotpVerifyRequest(BaseModel):
    """6-digit TOTP code or single-use recovery code to finish admin login."""

    code: str | None = Field(default=None, min_length=6, max_length=12)
    recovery_code: str | None = Field(default=None, min_length=6, max_length=32)


class AdminTokenResponse(BaseModel):
    """30-minute admin access token with no refresh token and optional one-time recovery codes."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    email: EmailStr
    role: Literal["admin"] = "admin"
    recovery_codes: list[str] | None = None


class AdminLogoutResponse(BaseModel):
    """Logout acknowledgement after revoking the admin token."""

    status: Literal["logged_out"] = "logged_out"
