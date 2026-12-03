from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_legal_research"
down_revision = "0003_legal_governance"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "legal_section_embeddings",
        sa.Column("section_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("legal_sections.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("model_name", sa.String(160), nullable=False),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("embedding", postgresql.JSONB(), nullable=False),
        sa.Column("content_sha256", sa.String(64), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_legal_section_embeddings_model", "legal_section_embeddings", ["model_name"])
    op.create_table(
        "legal_provision_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_section_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("legal_sections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_section_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("legal_sections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relationship_type", sa.String(40), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("source_reference", sa.Text(), nullable=False),
        sa.Column("verification_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("source_section_id <> target_section_id", name="ck_legal_provision_link_not_self"),
        sa.CheckConstraint("relationship_type IN ('historical_reference','amendment','repeal','procedural_relation','related')", name="ck_legal_provision_link_type"),
    )
    op.create_index("ix_legal_provision_links_source", "legal_provision_links", ["source_section_id"])
    op.create_index("ix_legal_provision_links_target", "legal_provision_links", ["target_section_id"])

def downgrade():
    op.drop_index("ix_legal_provision_links_target", table_name="legal_provision_links")
    op.drop_index("ix_legal_provision_links_source", table_name="legal_provision_links")
    op.drop_table("legal_provision_links")
    op.drop_index("ix_legal_section_embeddings_model", table_name="legal_section_embeddings")
    op.drop_table("legal_section_embeddings")
