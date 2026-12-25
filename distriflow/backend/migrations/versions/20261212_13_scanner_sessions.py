"""Restrict mobile inbound scanner sessions without changing accounts or stock."""
from alembic import op
import sqlalchemy as sa

revision = "20261212_13"
down_revision = "20261211_12"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("access_sessions", sa.Column("purpose", sa.String(30), nullable=False, server_default="web"))
    op.create_check_constraint("ck_session_purpose", "access_sessions", "purpose IN ('web','inbound-scanner')")


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM access_sessions WHERE purpose = 'inbound-scanner'")):
        raise RuntimeError("Revoke scanner sessions before removing their security boundary")
    op.drop_constraint("ck_session_purpose", "access_sessions", type_="check")
    op.drop_column("access_sessions", "purpose")
