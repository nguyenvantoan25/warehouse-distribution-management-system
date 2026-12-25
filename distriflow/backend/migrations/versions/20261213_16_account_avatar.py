"""Private account avatar, separate from credentials and domain data."""
from alembic import op
import sqlalchemy as sa

revision = "20261213_16"
down_revision = "20261212_15"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("user_avatars",
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("png", sa.LargeBinary(), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False))


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT COUNT(*) FROM user_avatars")):
        raise RuntimeError("Back up and explicitly remove avatars before downgrading")
    op.drop_table("user_avatars")
