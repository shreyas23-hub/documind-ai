from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009_storage_cleanup_tasks"
down_revision = "0008_precedent_intelligence"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "storage_cleanup_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False),
        sa.Column("operation", sa.String(30), nullable=False, server_default="delete_object"),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error_code", sa.String(80)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("operation IN ('delete_object')", name="ck_storage_cleanup_operation"),
        sa.CheckConstraint("status IN ('pending','retrying','completed','failed')", name="ck_storage_cleanup_status"),
        sa.CheckConstraint("attempts >= 0", name="ck_storage_cleanup_attempts"),
        sa.UniqueConstraint("storage_key", "operation", name="uq_storage_cleanup_key_operation"),
    )
    op.create_index(
        "ix_storage_cleanup_tasks_status_created",
        "storage_cleanup_tasks",
        ["status", "created_at"],
    )


def downgrade():
    op.drop_index("ix_storage_cleanup_tasks_status_created", table_name="storage_cleanup_tasks")
    op.drop_table("storage_cleanup_tasks")
