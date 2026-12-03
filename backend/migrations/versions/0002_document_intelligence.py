from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_doc_intel"
down_revision = "0001_phase3"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("user_documents", sa.Column("extracted_text", sa.Text(), nullable=True))
    op.add_column("user_documents", sa.Column("extraction_metadata", postgresql.JSONB(), nullable=True))
    op.add_column("user_documents", sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=True))

def downgrade():
    op.drop_column("user_documents", "extracted_at")
    op.drop_column("user_documents", "extraction_metadata")
    op.drop_column("user_documents", "extracted_text")
