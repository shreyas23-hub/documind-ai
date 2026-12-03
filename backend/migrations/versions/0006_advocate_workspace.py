from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = "0006_advocate_workspace"
down_revision = "0005_case_law_research"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("advocate_clients",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("advocate_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_name", sa.String(160), nullable=False), sa.Column("email", sa.String(254)), sa.Column("phone", sa.String(30)),
        sa.Column("reference_code", sa.String(80)), sa.Column("notes", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_advocate_clients_owner", "advocate_clients", ["advocate_id", "created_at"])
    op.create_table("advocate_matters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("advocate_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("advocate_clients.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(240), nullable=False), sa.Column("court_name", sa.String(255)), sa.Column("case_number", sa.String(120)),
        sa.Column("matter_type", sa.String(100)), sa.Column("status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("summary", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_advocate_matters_owner_updated", "advocate_matters", ["advocate_id", "updated_at"])
    op.create_table("advocate_hearings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("advocate_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("advocate_matters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("hearing_at", sa.DateTime(timezone=True), nullable=False), sa.Column("court_room", sa.String(120)), sa.Column("purpose", sa.String(500)),
        sa.Column("outcome_note", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_advocate_hearings_matter_date", "advocate_hearings", ["matter_id", "hearing_at"])
    op.create_table("advocate_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("advocate_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("advocate_matters.id", ondelete="CASCADE")),
        sa.Column("title", sa.String(240), nullable=False), sa.Column("due_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_advocate_tasks_owner_due", "advocate_tasks", ["advocate_id", "due_at"])

def downgrade():
    op.drop_index("ix_advocate_tasks_owner_due", table_name="advocate_tasks"); op.drop_table("advocate_tasks")
    op.drop_index("ix_advocate_hearings_matter_date", table_name="advocate_hearings"); op.drop_table("advocate_hearings")
    op.drop_index("ix_advocate_matters_owner_updated", table_name="advocate_matters"); op.drop_table("advocate_matters")
    op.drop_index("ix_advocate_clients_owner", table_name="advocate_clients"); op.drop_table("advocate_clients")
