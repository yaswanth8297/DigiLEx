"""Health check response schema."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response returned by GET /api/v1/health."""

    status: Literal["ok"]
    version: str
    time: datetime
