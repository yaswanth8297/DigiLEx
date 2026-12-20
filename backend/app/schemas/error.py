"""Standard error envelope schema."""

from pydantic import BaseModel


class ErrorBody(BaseModel):
    """Error payload containing a stable machine code and message."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Top-level wrapper for all API errors."""

    error: ErrorBody
