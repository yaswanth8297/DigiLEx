"""Unit tests for local and S3 storage service implementations."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.services.storage import (
    InvalidSignedTokenError,
    LocalStorageService,
    S3StorageService,
    StorageError,
    create_signed_file_token,
    verify_signed_file_token,
)


def test_local_storage_put_read_delete_and_path_traversal(tmp_path: Path) -> None:
    """LocalStorageService isolates files and rejects traversal keys."""
    service = LocalStorageService(base_dir=str(tmp_path), signing_secret="unit-test-secret")

    service.put_object("users/1/doc.pdf", b"hello", "application/pdf")
    assert service.read_object("users/1/doc.pdf") == b"hello"

    with pytest.raises(StorageError):
        service.put_object("../escape.pdf", b"bad", "application/pdf")

    service.delete_object("users/1/doc.pdf")
    with pytest.raises(StorageError):
        service.read_object("users/1/doc.pdf")


def test_signed_file_token_expiration() -> None:
    """Expired signed tokens are rejected."""
    expired = create_signed_file_token("users/1/doc.pdf", -10, "unit-test-secret")
    with pytest.raises(InvalidSignedTokenError):
        verify_signed_file_token(expired, "unit-test-secret")


def test_s3_storage_service_calls_boto3_client() -> None:
    """S3StorageService delegates put, presign, read, and delete to boto3."""
    mock_client = MagicMock()
    mock_client.generate_presigned_url.return_value = "https://r2.example.com/signed"
    mock_body = MagicMock()
    mock_body.read.return_value = b"s3-bytes"
    mock_client.get_object.return_value = {"Body": mock_body}

    with patch("app.services.storage.boto3.client", return_value=mock_client):
        service = S3StorageService(
            endpoint_url="https://r2.example.com",
            bucket_name="digilex-private",
            access_key_id="key",
            secret_access_key="secret",
        )

    service.put_object("users/1/a.pdf", b"data", "application/pdf")
    mock_client.put_object.assert_called_once_with(
        Bucket="digilex-private",
        Key="users/1/a.pdf",
        Body=b"data",
        ContentType="application/pdf",
    )

    assert service.get_signed_url("users/1/a.pdf", 300) == "https://r2.example.com/signed"
    assert service.read_object("users/1/a.pdf") == b"s3-bytes"
    service.delete_object("users/1/a.pdf")
    mock_client.delete_object.assert_called_once_with(
        Bucket="digilex-private",
        Key="users/1/a.pdf",
    )
