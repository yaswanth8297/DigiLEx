"""Storage service interface with local-disk and S3-compatible implementations."""

import base64
import hashlib
import hmac
import json
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import ClientError

from app.core.config import Settings, get_settings


class StorageError(Exception):
    """Raised when reading, writing, signing, or deleting a stored file fails."""


class InvalidSignedTokenError(StorageError):
    """Raised when a local signed download token is invalid or expired."""


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def create_signed_file_token(
    object_key: str,
    expires_in_seconds: int,
    secret: str,
) -> str:
    """Create an HMAC-SHA256 expiring download token for local private storage."""
    payload = json.dumps(
        {"key": object_key, "exp": int(time.time()) + expires_in_seconds},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    encoded_payload = _b64url_encode(payload)
    signature = hmac.new(
        secret.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{encoded_payload}.{_b64url_encode(signature)}"


def verify_signed_file_token(token: str, secret: str) -> str:
    """Validate an HMAC signed download token and return the object key."""
    parts = token.split(".")
    if len(parts) != 2:
        raise InvalidSignedTokenError("Malformed signed file token")

    encoded_payload, encoded_sig = parts
    expected_sig = hmac.new(
        secret.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()

    try:
        provided_sig = _b64url_decode(encoded_sig)
    except Exception as exc:
        raise InvalidSignedTokenError("Invalid signature encoding") from exc

    if not hmac.compare_digest(provided_sig, expected_sig):
        raise InvalidSignedTokenError("Invalid signed file signature")

    try:
        data = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
    except Exception as exc:
        raise InvalidSignedTokenError("Invalid signed token payload") from exc

    object_key = data.get("key")
    exp = data.get("exp")
    if not isinstance(object_key, str) or not object_key or not isinstance(exp, int):
        raise InvalidSignedTokenError("Incomplete signed token payload")
    if int(time.time()) > exp:
        raise InvalidSignedTokenError("Signed file URL has expired")

    return object_key


class StorageService(ABC):
    """Abstract private object storage backend."""

    @abstractmethod
    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        """Persist private file bytes under the given object key."""

    @abstractmethod
    def get_signed_url(self, key: str, expires_in_seconds: int) -> str:
        """Generate a short-lived signed download URL for the object key."""

    @abstractmethod
    def delete_object(self, key: str) -> None:
        """Delete an object key if it exists."""

    @abstractmethod
    def read_object(self, key: str) -> bytes:
        """Read raw bytes for an object key."""


class LocalStorageService(StorageService):
    """Filesystem-backed private storage for local development and tests."""

    def __init__(self, base_dir: str, signing_secret: str) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.signing_secret = signing_secret

    def _resolve_safe_path(self, key: str) -> Path:
        candidate = (self.base_dir / key).resolve()
        if candidate != self.base_dir and self.base_dir not in candidate.parents:
            raise StorageError("Invalid storage key")
        return candidate

    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        del content_type
        target = self._resolve_safe_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def get_signed_url(self, key: str, expires_in_seconds: int) -> str:
        token = create_signed_file_token(key, expires_in_seconds, self.signing_secret)
        return f"/api/v1/files/{token}"

    def delete_object(self, key: str) -> None:
        target = self._resolve_safe_path(key)
        if target.exists():
            target.unlink()

    def read_object(self, key: str) -> bytes:
        target = self._resolve_safe_path(key)
        if not target.is_file():
            raise StorageError("Stored file not found")
        return target.read_bytes()


class S3StorageService(StorageService):
    """S3-compatible private object storage (Supabase Storage or Cloudflare R2)."""

    def __init__(
        self,
        endpoint_url: str,
        bucket_name: str,
        access_key_id: str,
        secret_access_key: str,
        region_name: str = "auto",
    ) -> None:
        self.bucket_name = bucket_name
        self._client: Any = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name=region_name,
            config=BotoConfig(signature_version="s3v4"),
        )

    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        try:
            self._client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
        except ClientError as exc:
            raise StorageError("Failed to upload file to object storage") from exc

    def get_signed_url(self, key: str, expires_in_seconds: int) -> str:
        try:
            url: str = self._client.generate_presigned_url(
                ClientMethod="get_object",
                Params={"Bucket": self.bucket_name, "Key": key},
                ExpiresIn=expires_in_seconds,
            )
            return url
        except ClientError as exc:
            raise StorageError("Failed to generate signed download URL") from exc

    def delete_object(self, key: str) -> None:
        try:
            self._client.delete_object(Bucket=self.bucket_name, Key=key)
        except ClientError as exc:
            raise StorageError("Failed to delete file from object storage") from exc

    def read_object(self, key: str) -> bytes:
        try:
            response = self._client.get_object(Bucket=self.bucket_name, Key=key)
            body: bytes = response["Body"].read()
            return body
        except ClientError as exc:
            raise StorageError("Failed to read file from object storage") from exc


def get_storage_service(settings: Settings | None = None) -> StorageService:
    """Instantiate the configured storage backend from environment settings."""
    cfg = settings or get_settings()
    if cfg.storage_backend == "s3":
        return S3StorageService(
            endpoint_url=cfg.s3_endpoint_url,
            bucket_name=cfg.s3_bucket_name,
            access_key_id=cfg.s3_access_key_id,
            secret_access_key=cfg.s3_secret_access_key,
            region_name=cfg.s3_region,
        )
    return LocalStorageService(
        base_dir=cfg.storage_local_dir,
        signing_secret=cfg.storage_signing_secret,
    )
