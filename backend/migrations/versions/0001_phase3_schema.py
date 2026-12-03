from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_phase3"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.execute("CREATE TYPE account_role AS ENUM ('citizen', 'advocate', 'admin')")
    op.execute("CREATE TYPE verification_status AS ENUM ('pending', 'verified', 'rejected')")

    op.create_table("user_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("display_name", sa.String(120)),
        sa.Column("preferred_language", sa.String(12), nullable=False, server_default="en"),
        sa.Column("account_role", postgresql.ENUM(name="account_role", create_type=False), nullable=False, server_default="citizen"),
        sa.Column("advocate_verification", postgresql.ENUM(name="verification_status", create_type=False), nullable=False, server_default="pending"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_table("legal_acts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("short_title", sa.String(255), nullable=False),
        sa.Column("official_title", sa.String(500), nullable=False),
        sa.Column("act_number", sa.String(80)),
        sa.Column("jurisdiction", sa.String(100), nullable=False, server_default="India"),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True)),
        sa.Column("verification_status", sa.String(30), nullable=False, server_default="unverified"),
        sa.Column("last_verified_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_legal_acts_jurisdiction_status", "legal_acts", ["jurisdiction", "verification_status"])
    op.create_table("legal_sections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("act_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("legal_acts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_number", sa.String(80), nullable=False),
        sa.Column("heading", sa.String(500)),
        sa.Column("official_text", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text()),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True)),
        sa.Column("effective_until", sa.DateTime(timezone=True)),
        sa.Column("verification_status", sa.String(30), nullable=False, server_default="unverified"),
        sa.Column("last_verified_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("act_id", "section_number", name="uq_legal_sections_act_section"))
    op.create_index("ix_legal_sections_section_number", "legal_sections", ["section_number"])
    op.create_table("user_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False, unique=True),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("processing_status", sa.String(30), nullable=False, server_default="uploaded"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_table("conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False, server_default="New conversation"),
        sa.Column("mode", sa.String(30), nullable=False, server_default="citizen"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_table("messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("citations", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_table("subscriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(30), nullable=False, server_default="razorpay"),
        sa.Column("provider_subscription_id", sa.String(150), unique=True),
        sa.Column("plan_code", sa.String(80), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="inactive"),
        sa.Column("current_period_end", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_table("audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True)),
        sa.Column("action", sa.String(120), nullable=False),
        sa.Column("resource_type", sa.String(80), nullable=False),
        sa.Column("resource_id", sa.String(150)),
        sa.Column("outcome", sa.String(30), nullable=False, server_default="success"),
        sa.Column("event_metadata", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))

    op.create_index("ix_user_documents_owner_created", "user_documents", ["owner_id", "created_at"])
    op.create_index("ix_conversations_owner_updated", "conversations", ["owner_id", "updated_at"])
    op.create_index("ix_messages_conversation_created", "messages", ["conversation_id", "created_at"])
    op.create_index("ix_audit_logs_actor_created", "audit_logs", ["actor_id", "created_at"])

    for table in ("user_profiles", "user_documents", "conversations", "messages", "subscriptions"):
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')

    op.execute("CREATE POLICY profile_select_own ON user_profiles FOR SELECT TO authenticated USING (id = auth.uid())")
    op.execute("CREATE POLICY profile_update_own ON user_profiles FOR UPDATE TO authenticated USING (id = auth.uid()) WITH CHECK (id = auth.uid())")
    op.execute("CREATE POLICY documents_owner_all ON user_documents FOR ALL TO authenticated USING (owner_id = auth.uid()) WITH CHECK (owner_id = auth.uid())")
    op.execute("CREATE POLICY conversations_owner_all ON conversations FOR ALL TO authenticated USING (owner_id = auth.uid()) WITH CHECK (owner_id = auth.uid())")
    op.execute("CREATE POLICY messages_owner_all ON messages FOR ALL TO authenticated USING (EXISTS (SELECT 1 FROM conversations c WHERE c.id = conversation_id AND c.owner_id = auth.uid())) WITH CHECK (EXISTS (SELECT 1 FROM conversations c WHERE c.id = conversation_id AND c.owner_id = auth.uid()))")
    op.execute("CREATE POLICY subscriptions_owner_select ON subscriptions FOR SELECT TO authenticated USING (owner_id = auth.uid())")

    op.execute("ALTER TABLE legal_acts ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE legal_sections ENABLE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY legal_acts_public_read ON legal_acts FOR SELECT TO anon, authenticated USING (true)")
    op.execute("CREATE POLICY legal_sections_public_read ON legal_sections FOR SELECT TO anon, authenticated USING (true)")
    op.execute("GRANT SELECT ON legal_acts, legal_sections TO anon, authenticated")
    op.execute("GRANT SELECT ON user_profiles TO authenticated")
    op.execute("GRANT UPDATE (display_name, preferred_language) ON user_profiles TO authenticated")

def downgrade():
    for table in ("messages", "conversations", "user_documents", "subscriptions", "user_profiles", "legal_sections", "legal_acts", "audit_logs"):
        op.drop_table(table)
    op.execute("DROP TYPE IF EXISTS verification_status")
    op.execute("DROP TYPE IF EXISTS account_role")
