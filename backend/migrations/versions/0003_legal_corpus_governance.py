from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_legal_governance"
down_revision = "0002_doc_intel"
branch_labels = None
depends_on = None

def upgrade():
    for table in ("legal_acts", "legal_sections"):
        op.add_column(table, sa.Column("source_kind", sa.String(40), nullable=False, server_default="official_gazette"))
        op.add_column(table, sa.Column("source_reference", sa.Text(), nullable=True))
        op.add_column(table, sa.Column("amendment_reference", sa.Text(), nullable=True))
        op.add_column(table, sa.Column("text_sha256", sa.String(64), nullable=True))
        op.add_column(table, sa.Column("submitted_by", postgresql.UUID(as_uuid=True), nullable=True))
        op.add_column(table, sa.Column("approved_by", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_table("legal_review_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("reviewer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("resource_type", sa.String(30), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("source_url_checked", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_legal_review_events_resource", "legal_review_events", ["resource_type", "resource_id", "created_at"])

def downgrade():
    op.drop_index("ix_legal_review_events_resource", table_name="legal_review_events")
    op.drop_table("legal_review_events")
    for table in ("legal_sections", "legal_acts"):
        for col in ("approved_by", "submitted_by", "text_sha256", "amendment_reference", "source_reference", "source_kind"):
            op.drop_column(table, col)
