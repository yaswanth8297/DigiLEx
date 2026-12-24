"""TOTP (2FA), Fernet secret encryption, QR generation, and recovery codes (R3)."""

import base64
import hashlib
import io
import secrets
from datetime import UTC, datetime

import pyotp
import qrcode
from cryptography.fernet import Fernet
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.models import AdminRecoveryCode

RECOVERY_CODE_COUNT = 10


def _build_fernet(settings: Settings) -> Fernet:
    """Return a Fernet cipher from TOTP_ENCRYPTION_KEY (or dev fallback outside prod)."""
    raw_key = settings.totp_encryption_key.strip()
    if raw_key:
        return Fernet(raw_key.encode("utf-8"))
    if settings.environment.lower() not in {"local", "dev", "test"}:
        raise ValueError("TOTP_ENCRYPTION_KEY must be set in non-local environments")
    # Deterministic dev/test key derived from jwt_secret_key when unset locally.
    digest = hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def generate_totp_secret() -> str:
    """Generate a new Base32 TOTP secret."""
    return pyotp.random_base32()


def encrypt_totp_secret(secret: str, settings: Settings) -> str:
    """Encrypt a Base32 TOTP secret using Fernet."""
    return _build_fernet(settings).encrypt(secret.encode("utf-8")).decode("ascii")


def decrypt_totp_secret(encrypted_secret: str, settings: Settings) -> str:
    """Decrypt a stored Fernet-encrypted TOTP secret."""
    return _build_fernet(settings).decrypt(encrypted_secret.encode("ascii")).decode("utf-8")


def build_provisioning_uri(secret: str, email: str, issuer: str = "DigiLEx Admin") -> str:
    """Build an otpauth:// provisioning URI for authenticator apps."""
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer)


def build_qr_data_url(provisioning_uri: str) -> str:
    """Render an otpauth URI as a base64 PNG data URL using qrcode + Pillow."""
    qr = qrcode.QRCode(version=1, box_size=6, border=2)
    qr.add_data(provisioning_uri)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#14202B", back_color="#FFFFFF")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def verify_totp_code(secret: str, code: str, *, valid_window: int = 1) -> bool:
    """Verify a 6-digit TOTP code against the secret with tight clock drift tolerance."""
    cleaned = code.strip().replace(" ", "")
    if not cleaned.isdigit() or len(cleaned) != 6:
        return False
    return bool(pyotp.TOTP(secret).verify(cleaned, valid_window=valid_window))


def generate_and_store_recovery_codes(
    db: Session,
    user_id: str,
    count: int = RECOVERY_CODE_COUNT,
) -> list[str]:
    """Replace existing recovery codes and return new plaintext single-use codes once."""
    db.execute(delete(AdminRecoveryCode).where(AdminRecoveryCode.user_id == user_id))
    plain_codes: list[str] = []
    for _ in range(count):
        code = f"{secrets.token_hex(3)}-{secrets.token_hex(3)}".upper()
        plain_codes.append(code)
        db.add(
            AdminRecoveryCode(
                user_id=user_id,
                code_hash=hash_password(code),
                used_at=None,
            )
        )
    db.flush()
    return plain_codes


def consume_recovery_code(db: Session, user_id: str, raw_code: str) -> bool:
    """Verify and permanently mark a single-use recovery code as consumed."""
    candidate = raw_code.strip().upper()
    if not candidate:
        return False
    rows = list(
        db.scalars(
            select(AdminRecoveryCode).where(
                AdminRecoveryCode.user_id == user_id,
                AdminRecoveryCode.used_at.is_(None),
            )
        ).all()
    )
    for row in rows:
        if verify_password(candidate, row.code_hash):
            row.used_at = datetime.now(UTC)
            db.add(row)
            db.flush()
            return True
    return False
