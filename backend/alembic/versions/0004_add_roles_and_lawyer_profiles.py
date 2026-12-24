"""Add user roles, auth state fields, and lawyer_profiles table (v2 R1, L1).

Revision ID: 0004_add_roles_and_lawyer
Revises: 0003_add_message_created_at
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_add_roles_and_lawyer"
down_revision: str | None = "0003_add_message_created_at"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("role", sa.String(length=16), nullable=False, server_default="citizen"),
    )
    op.add_column(
        "users",
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
    )
    op.add_column(
        "users",
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("failed_login_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "users",
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users",
        sa.Column("totp_secret_encrypted", sa.Text(), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("totp_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_users_role", "users", ["role"], unique=False)

    op.create_table(
        "lawyer_profiles",
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("enrolment_no", sa.String(length=64), nullable=False),
        sa.Column("state_bar_council", sa.String(length=128), nullable=False),
        sa.Column("practice_areas", sa.JSON(), nullable=False),
        sa.Column("courts", sa.JSON(), nullable=False),
        sa.Column("languages", sa.JSON(), nullable=False),
        sa.Column(
            "verification_status",
            sa.String(length=16),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "verified_by",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_lawyer_profiles_enrolment_no",
        "lawyer_profiles",
        ["enrolment_no"],
        unique=True,
    )
    op.create_index(
        "ix_lawyer_profiles_verification_status",
        "lawyer_profiles",
        ["verification_status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_lawyer_profiles_verification_status", table_name="lawyer_profiles")
    op.drop_index("ix_lawyer_profiles_enrolment_no", table_name="lawyer_profiles")
    op.drop_table("lawyer_profiles")

    op.drop_index("ix_users_role", table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("totp_enabled")
        batch_op.drop_column("totp_secret_encrypted")
        batch_op.drop_column("must_change_password")
        batch_op.drop_column("locked_until")
        batch_op.drop_column("failed_login_count")
        batch_op.drop_column("last_login_at")
        batch_op.drop_column("status")
        batch_op.drop_column("role")
