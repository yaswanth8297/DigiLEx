"""Create or update the initial admin account from environment variables (R3).

Usage:
    ADMIN_EMAIL=admin@example.com ADMIN_INITIAL_PASSWORD='...' python scripts/create_admin.py
"""

import os
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import get_session_factory  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import User  # noqa: E402
from app.services.audit import audit  # noqa: E402

MIN_ADMIN_PASSWORD_LENGTH = 12


def create_or_update_admin(db: Session, email: str, initial_password: str) -> tuple[User, bool]:
    """Create or update one admin user with must_change_password=True."""
    normalized_email = email.strip().lower()
    if not normalized_email or "@" not in normalized_email:
        raise ValueError("ADMIN_EMAIL must be a valid email address")
    if len(initial_password) < MIN_ADMIN_PASSWORD_LENGTH:
        raise ValueError(
            f"ADMIN_INITIAL_PASSWORD must be at least {MIN_ADMIN_PASSWORD_LENGTH} characters"
        )

    existing = db.scalar(select(User).where(User.email == normalized_email))
    created = existing is None
    if existing is not None:
        existing.role = "admin"
        existing.status = "active"
        existing.password_hash = hash_password(initial_password)
        existing.must_change_password = True
        existing.failed_login_count = 0
        existing.locked_until = None
        user = existing
    else:
        user = User(
            email=normalized_email,
            password_hash=hash_password(initial_password),
            role="admin",
            status="active",
            must_change_password=True,
            totp_enabled=False,
            language="en",
            text_size="normal",
        )
        db.add(user)

    db.flush()
    audit(
        db,
        None,
        None,
        action="admin.bootstrap_create" if created else "admin.bootstrap_update",
        target_type="user",
        target_id=user.id,
        before=None,
        after={"role": "admin", "status": "active", "must_change_password": True},
        commit=False,
    )
    db.commit()
    db.refresh(user)
    return user, created


def main() -> int:
    """CLI entrypoint reading ADMIN_EMAIL and ADMIN_INITIAL_PASSWORD from env."""
    email = os.getenv("ADMIN_EMAIL", "").strip()
    password = os.getenv("ADMIN_INITIAL_PASSWORD", "")
    if not email or not password:
        print(
            "ERROR: Both ADMIN_EMAIL and ADMIN_INITIAL_PASSWORD must be set in the environment.",
            file=sys.stderr,
        )
        return 1
    if len(password) < MIN_ADMIN_PASSWORD_LENGTH:
        print(
            f"ERROR: ADMIN_INITIAL_PASSWORD must be at least "
            f"{MIN_ADMIN_PASSWORD_LENGTH} characters.",
            file=sys.stderr,
        )
        return 1

    factory = get_session_factory()
    with factory() as db:
        user, created = create_or_update_admin(db, email, password)
        verb = "Created" if created else "Updated"
        print(f"{verb} admin account {user.email} (must_change_password=false).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
