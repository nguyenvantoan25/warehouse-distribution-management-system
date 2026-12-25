"""Persist per-account read state for committed in-app notifications."""
from alembic import op
import sqlalchemy as sa

revision = "20261208_10"
down_revision = "20261203_09"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("notification_reads",
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("event_id", sa.String(), sa.ForeignKey("audit_logs.id"), primary_key=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=False))


def downgrade():
    op.drop_table("notification_reads")
