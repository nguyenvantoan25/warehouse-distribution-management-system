"""Warehouse-owned distribution stock; do not reassign existing retailer stock."""

from alembic import op
import sqlalchemy as sa

revision = "20261128_05"
down_revision = "20261126_04"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("warehouses", sa.Column("owner_id", sa.String(), nullable=True))
    op.create_foreign_key(
        "fk_warehouses_owner", "warehouses", "organizations", ["owner_id"], ["id"]
    )
    op.create_unique_constraint("uq_warehouses_owner", "warehouses", ["owner_id"])


def downgrade():
    op.drop_constraint("uq_warehouses_owner", "warehouses", type_="unique")
    op.drop_constraint("fk_warehouses_owner", "warehouses", type_="foreignkey")
    op.drop_column("warehouses", "owner_id")
