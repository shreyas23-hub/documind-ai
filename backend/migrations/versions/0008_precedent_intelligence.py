from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008_precedent_intelligence"
down_revision = "0007_payments"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "precedent_treatments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_judgment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("case_law_judgments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_judgment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("case_law_judgments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("treatment_type", sa.String(24), nullable=False),
        sa.Column("evidence_quote", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_reference", sa.Text(), nullable=False),
        sa.Column("verification_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("submitted_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True)),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("reviewed_source_url", sa.Text()),
        sa.Column("review_notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("treatment_type IN ('followed','considered','distinguished','overruled','reversed','stayed','affirmed')", name="ck_precedent_treatment_type"),
        sa.CheckConstraint("verification_status IN ('pending','verified','rejected')", name="ck_precedent_verification_status"),
        sa.CheckConstraint("source_judgment_id <> target_judgment_id", name="ck_precedent_distinct_judgments"),
        sa.UniqueConstraint("source_judgment_id", "target_judgment_id", "treatment_type", "source_reference", name="uq_precedent_treatment_evidence"),
    )
    op.create_index("ix_precedent_treatments_target_status", "precedent_treatments", ["target_judgment_id", "verification_status"])
    op.create_index("ix_precedent_treatments_source_status", "precedent_treatments", ["source_judgment_id", "verification_status"])

def downgrade():
    op.drop_index("ix_precedent_treatments_source_status", table_name="precedent_treatments")
    op.drop_index("ix_precedent_treatments_target_status", table_name="precedent_treatments")
    op.drop_table("precedent_treatments")
