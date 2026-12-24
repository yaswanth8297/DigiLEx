"""Add cases, sub-resources, documents.case_ref, messages.case_id, and backfill (v2 R5).

Revision ID: 0007_add_cases_workspace
Revises: 0006_add_admin_auth_tables
Create Date: 2026-12-24
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0007_add_cases_workspace"
down_revision: str | None = "0006_add_admin_auth_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cases",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "owner_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("case_number", sa.String(length=128), nullable=True),
        sa.Column("court", sa.String(length=255), nullable=True),
        sa.Column("case_type", sa.String(length=64), nullable=True),
        sa.Column("stage", sa.String(length=64), nullable=True),
        sa.Column("client_name", sa.String(length=255), nullable=True),
        sa.Column("opposite_party", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_cases_owner_id", "cases", ["owner_id"])
    op.create_index("ix_cases_case_number", "cases", ["case_number"])
    op.create_index("ix_cases_stage", "cases", ["stage"])
    op.create_index("ix_cases_status", "cases", ["status"])
    op.create_index("ix_cases_owner_status", "cases", ["owner_id", "status"])

    op.create_table(
        "case_notes",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "case_id",
            sa.String(length=36),
            sa.ForeignKey("cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "clause_id",
            sa.String(length=36),
            sa.ForeignKey("clauses.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_case_notes_case_id", "case_notes", ["case_id"])
    op.create_index("ix_case_notes_clause_id", "case_notes", ["clause_id"])

    op.create_table(
        "hearings",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "case_id",
            sa.String(length=36),
            sa.ForeignKey("cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("hearing_date", sa.Date(), nullable=False),
        sa.Column("stage", sa.String(length=128), nullable=True),
        sa.Column("outcome", sa.Text(), nullable=True),
        sa.Column("next_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("reminder_offsets_days", sa.JSON(), nullable=False),
    )
    op.create_index("ix_hearings_case_id", "hearings", ["case_id"])
    op.create_index("ix_hearings_hearing_date", "hearings", ["hearing_date"])
    op.create_index("ix_hearings_case_date", "hearings", ["case_id", "hearing_date"])

    op.create_table(
        "case_tasks",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "case_id",
            sa.String(length=36),
            sa.ForeignKey("cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("priority", sa.String(length=16), nullable=False, server_default="medium"),
        sa.Column("done", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_case_tasks_case_id", "case_tasks", ["case_id"])
    op.create_index("ix_case_tasks_due_date", "case_tasks", ["due_date"])

    op.create_table(
        "case_evidence",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "case_id",
            sa.String(length=36),
            sa.ForeignKey("cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(length=16), nullable=False, server_default="exhibit"),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
    )
    op.create_index("ix_case_evidence_case_id", "case_evidence", ["case_id"])

    op.create_table(
        "case_authorities",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "case_id",
            sa.String(length=36),
            sa.ForeignKey("cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "law_chunk_id",
            sa.String(length=36),
            sa.ForeignKey("law_chunks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("note", sa.Text(), nullable=True),
        sa.UniqueConstraint("case_id", "law_chunk_id", name="uq_case_authority_chunk"),
    )
    op.create_index("ix_case_authorities_case_id", "case_authorities", ["case_id"])
    op.create_index("ix_case_authorities_law_chunk_id", "case_authorities", ["law_chunk_id"])

    with op.batch_alter_table("documents") as batch_op:
        batch_op.add_column(sa.Column("case_ref", sa.String(length=36), nullable=True))
        batch_op.create_foreign_key(
            "fk_documents_case_ref",
            "cases",
            ["case_ref"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_documents_case_ref", ["case_ref"])

    with op.batch_alter_table("messages") as batch_op:
        batch_op.add_column(sa.Column("case_id", sa.String(length=36), nullable=True))
        batch_op.create_foreign_key(
            "fk_messages_case_id",
            "cases",
            ["case_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_messages_case_id", ["case_id"])

    # Data migration: create one case per distinct non-empty documents.case_id for each lawyer.
    conn = op.get_bind()
    lawyer_rows = conn.execute(
        sa.text("SELECT id FROM users WHERE role = 'lawyer'")
    ).fetchall()
    now = datetime.now(UTC)
    cases_table = sa.table(
        "cases",
        sa.column("id", sa.String),
        sa.column("owner_id", sa.String),
        sa.column("title", sa.String),
        sa.column("status", sa.String),
        sa.column("tags", sa.JSON),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    for (lawyer_id,) in lawyer_rows:
        distinct_tags = conn.execute(
            sa.text(
                "SELECT DISTINCT case_id FROM documents "
                "WHERE user_id = :uid AND case_id IS NOT NULL AND TRIM(case_id) != ''"
            ),
            {"uid": lawyer_id},
        ).fetchall()
        for (raw_case_tag,) in distinct_tags:
            tag = str(raw_case_tag).strip()
            if not tag:
                continue
            new_case_id = str(uuid4())
            conn.execute(
                cases_table.insert().values(
                    id=new_case_id,
                    owner_id=lawyer_id,
                    title=tag[:255],
                    status="open",
                    tags=[],
                    created_at=now,
                )
            )
            conn.execute(
                sa.text(
                    "UPDATE documents SET case_ref = :cref "
                    "WHERE user_id = :uid AND case_id = :cid"
                ),
                {"cref": new_case_id, "uid": lawyer_id, "cid": raw_case_tag},
            )


def downgrade() -> None:
    with op.batch_alter_table("messages") as batch_op:
        batch_op.drop_index("ix_messages_case_id")
        batch_op.drop_constraint("fk_messages_case_id", type_="foreignkey")
        batch_op.drop_column("case_id")

    with op.batch_alter_table("documents") as batch_op:
        batch_op.drop_index("ix_documents_case_ref")
        batch_op.drop_constraint("fk_documents_case_ref", type_="foreignkey")
        batch_op.drop_column("case_ref")

    op.drop_index("ix_case_authorities_law_chunk_id", table_name="case_authorities")
    op.drop_index("ix_case_authorities_case_id", table_name="case_authorities")
    op.drop_table("case_authorities")

    op.drop_index("ix_case_evidence_case_id", table_name="case_evidence")
    op.drop_table("case_evidence")

    op.drop_index("ix_case_tasks_due_date", table_name="case_tasks")
    op.drop_index("ix_case_tasks_case_id", table_name="case_tasks")
    op.drop_table("case_tasks")

    op.drop_index("ix_hearings_case_date", table_name="hearings")
    op.drop_index("ix_hearings_hearing_date", table_name="hearings")
    op.drop_table("hearings")

    op.drop_index("ix_case_notes_clause_id", table_name="case_notes")
    op.drop_index("ix_case_notes_case_id", table_name="case_notes")
    op.drop_table("case_notes")

    op.drop_index("ix_cases_owner_status", table_name="cases")
    op.drop_index("ix_cases_status", table_name="cases")
    op.drop_index("ix_cases_stage", table_name="cases")
    op.drop_index("ix_cases_case_number", table_name="cases")
    op.drop_index("ix_cases_owner_id", table_name="cases")
    op.drop_table("cases")
