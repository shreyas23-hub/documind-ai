from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_payments"
down_revision = "0006_advocate_workspace"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "payment_orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan_code", sa.String(80), nullable=False),
        sa.Column("amount_paise", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("provider_order_id", sa.String(150), nullable=False),
        sa.Column("provider_payment_id", sa.String(150)),
        sa.Column("status", sa.String(24), nullable=False, server_default="created"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("amount_paise > 0", name="ck_payment_orders_positive_amount"),
        sa.CheckConstraint("status IN ('created','paid','failed','expired')", name="ck_payment_orders_status"),
        sa.UniqueConstraint("provider_order_id", name="uq_payment_orders_provider_order"),
        sa.UniqueConstraint("provider_payment_id", name="uq_payment_orders_provider_payment"),
    )
    op.create_index("ix_payment_orders_owner_created", "payment_orders", ["owner_id", "created_at"])
    op.create_table(
        "payment_webhook_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("provider_event_id", sa.String(180), nullable=False, unique=True),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

def downgrade():
    op.drop_table("payment_webhook_events")
    op.drop_index("ix_payment_orders_owner_created", table_name="payment_orders")
    op.drop_table("payment_orders")
