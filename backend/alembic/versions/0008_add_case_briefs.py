"""Add case_briefs table for versioned lawyer case briefs (R6, L4).

Revision ID: 0008_add_case_briefs
Revises: 0007_add_cases_workspace
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_add_case_briefs"
down_revision: str | None = "0007_add_cases_workspace"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "case_briefs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("case_id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("brief_json", sa.JSON(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "edited_by_user",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column(
            "is_stale",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("case_id", "version", name="uq_case_brief_case_version"),
    )
    op.create_index("ix_case_briefs_case_id", "case_briefs", ["case_id"])
    op.create_index(
        "ix_case_briefs_case_generated",
        "case_briefs",
        ["case_id", "generated_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_case_briefs_case_generated", table_name="case_briefs")
    op.drop_index("ix_case_briefs_case_id", table_name="case_briefs")
    op.drop_table("case_briefs")
