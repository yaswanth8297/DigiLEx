"""Add created_at column to messages for chronological chat history ordering (FR10).

Revision ID: 0003_add_message_created_at
Revises: 0002_add_document_pii_maps
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_message_created_at"
down_revision: str | None = "0002_add_document_pii_maps"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "messages",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_column("messages", "created_at")
