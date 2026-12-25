"""Optional encrypted password copy for explicitly reauthenticated administrators."""
from alembic import op
import sqlalchemy as sa

revision = "20261203_09"
down_revision = "20261203_08"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("password_ciphertext", sa.String(), nullable=True))


def downgrade():
    op.drop_column("users", "password_ciphertext")
