"""Application settings loaded from environment variables."""

import json
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_DEFAULT_DEV_JWT_SECRET = "change-me-local-dev-secret-key-min-32-chars"
_DEFAULT_DEV_STORAGE_SECRET = "change-me-local-storage-signing-secret"


class Settings(BaseSettings):
    """Typed runtime settings for the DigiLEx API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "DigiLEx API"
    app_version: str = "0.1.0"
    environment: str = "local"
    log_level: str = "INFO"
    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost",
        "capacitor://localhost",
        "https://localhost",
    ]
    database_url: str = "postgresql+psycopg://digilex:digilex@localhost:5432/digilex"

    # Auth / JWT
    jwt_secret_key: str = _DEFAULT_DEV_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    login_rate_limit_per_minute: int = 5
    ai_rate_limit_per_minute: int = 20

    # Admin Auth / 2FA (R3)
    admin_access_token_expire_minutes: int = 30
    admin_pre_auth_expire_minutes: int = 10
    admin_login_rate_limit_per_minute: int = 3
    admin_lockout_failures: int = 5
    admin_lockout_minutes: int = 15
    totp_encryption_key: str = ""

    # Password reset & SMTP email (Gmail App Password supported)
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "DigiLEx Support"
    smtp_timeout_seconds: float = 15.0
    password_reset_code_expire_minutes: int = 15
    password_reset_max_attempts: int = 5
    password_reset_rate_limit_per_minute: int = 3

    # Storage
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: str = "./storage"
    storage_signing_secret: str = _DEFAULT_DEV_STORAGE_SECRET
    signed_url_expire_seconds: int = 900
    max_upload_mb: int = 15
    s3_endpoint_url: str = ""
    s3_bucket_name: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_region: str = "auto"

    # LLM providers (Phase 2a)
    llm_provider: Literal["gemini", "disabled"] = "disabled"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    llm_fallback_provider: Literal["openai_compatible", "disabled"] = "disabled"
    llm_fallback_base_url: str = "https://api.groq.com/openai/v1"
    llm_fallback_api_key: str = ""
    llm_fallback_model: str = "llama-3.3-70b-versatile"
    llm_rpm_limit: int = 10
    llm_max_retries: int = 3
    llm_timeout_seconds: float = 45.0
    llm_cache_max_items: int = 256

    # Embeddings and RAG (Phase 2b)
    embedding_provider: Literal["local", "gemini"] = "local"
    gemini_embedding_model: str = "gemini-embedding-001"
    rag_top_k: int = 6
    rag_min_similarity: float = 0.12

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        """Parse CORS origins from a JSON array string, comma-separated string, or list."""
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        raise ValueError(
            "CORS_ORIGINS must be a list, JSON array string, or comma-separated string"
        )

    @property
    def max_upload_bytes(self) -> int:
        """Maximum allowed upload size in bytes."""
        return self.max_upload_mb * 1024 * 1024

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Reject insecure default secrets and incomplete S3 config outside local dev."""
        is_prod = self.environment.lower() not in {"local", "dev", "test"}
        if is_prod and (
            self.jwt_secret_key == _DEFAULT_DEV_JWT_SECRET or len(self.jwt_secret_key) < 32
        ):
            raise ValueError("JWT_SECRET_KEY must be a strong secret in non-local environments")
        if is_prod and self.storage_backend == "local" and (
            self.storage_signing_secret == _DEFAULT_DEV_STORAGE_SECRET
        ):
            raise ValueError(
                "STORAGE_SIGNING_SECRET must be set when using local storage outside dev"
            )
        if self.storage_backend == "s3":
            missing = [
                name
                for name, val in [
                    ("S3_ENDPOINT_URL", self.s3_endpoint_url),
                    ("S3_BUCKET_NAME", self.s3_bucket_name),
                    ("S3_ACCESS_KEY_ID", self.s3_access_key_id),
                    ("S3_SECRET_ACCESS_KEY", self.s3_secret_access_key),
                ]
                if not val
            ]
            if missing:
                raise ValueError(
                    f"Missing required S3 configuration: {', '.join(missing)}"
                )
        if is_prod:
            if not self.totp_encryption_key.strip():
                raise ValueError(
                    "TOTP_ENCRYPTION_KEY must be set in non-local environments"
                )
            try:
                from cryptography.fernet import Fernet

                Fernet(self.totp_encryption_key.strip().encode("utf-8"))
            except Exception as exc:
                raise ValueError("TOTP_ENCRYPTION_KEY must be a valid Fernet key") from exc
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
