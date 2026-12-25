"""Independent operational location availability; existing stock is unchanged."""
from alembic import op
import sqlalchemy as sa

revision = '20261212_15'
down_revision = '20261212_14'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('storage_locations', sa.Column('is_blocked', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('storage_locations', sa.Column('version', sa.Integer(), nullable=False, server_default='1'))


def downgrade():
    # A downgrade would silently reopen blocked positions. Require explicit resolution first.
    connection = op.get_bind()
    if connection.scalar(sa.text('SELECT COUNT(*) FROM storage_locations WHERE is_blocked')):
        raise RuntimeError('Unblock locations explicitly before downgrading; never silently reopen them')
    op.drop_column('storage_locations', 'version')
    op.drop_column('storage_locations', 'is_blocked')
