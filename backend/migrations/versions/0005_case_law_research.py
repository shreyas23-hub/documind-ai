from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_case_law_research"
down_revision = "0004_legal_research"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "case_law_judgments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("court_name", sa.String(255), nullable=False),
        sa.Column("court_level", sa.String(30), nullable=False),
        sa.Column("case_title", sa.String(700), nullable=False),
        sa.Column("neutral_citation", sa.String(160)),
        sa.Column("reported_citation", sa.String(300)),
        sa.Column("case_number", sa.String(200)),
        sa.Column("decision_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("bench", sa.String(500)),
        sa.Column("judges", sa.Text()),
        sa.Column("subject_tags", postgresql.JSONB()),
        sa.Column("headnote", sa.Text()),
        sa.Column("judgment_text", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_reference", sa.Text(), nullable=False),
        sa.Column("text_sha256", sa.String(64), nullable=False),
        sa.Column("verification_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("submitted_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True)),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("review_notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("court_level IN ('supreme_court','high_court','district_court','tribunal')", name="ck_case_law_court_level"),
        sa.CheckConstraint("verification_status IN ('pending','verified','rejected')", name="ck_case_law_verification_status"),
        sa.UniqueConstraint("court_name", "neutral_citation", name="uq_case_law_court_neutral_citation"),
    )
    op.create_index("ix_case_law_judgments_court_date", "case_law_judgments", ["court_name", "decision_date"])
    op.create_index("ix_case_law_judgments_status_date", "case_law_judgments", ["verification_status", "decision_date"])

def downgrade():
    op.drop_index("ix_case_law_judgments_status_date", table_name="case_law_judgments")
    op.drop_index("ix_case_law_judgments_court_date", table_name="case_law_judgments")
    op.drop_table("case_law_judgments")
