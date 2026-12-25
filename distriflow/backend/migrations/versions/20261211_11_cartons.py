"""Individual carton identity and one SKU home location, without legacy backfill."""
from alembic import op
import sqlalchemy as sa

revision = "20261211_11"
down_revision = "20261208_10"
branch_labels = None
depends_on = None


def upgrade():
    for table in ["inbound_requests", "outbound_requests"]:
        op.add_column(table, sa.Column("carton_tracking", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table("sku_locations",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("warehouse_id", sa.String(), sa.ForeignKey("warehouses.id"), nullable=False),
        sa.Column("sku_id", sa.String(), sa.ForeignKey("skus.id"), nullable=False),
        sa.Column("location_id", sa.String(), sa.ForeignKey("storage_locations.id"), nullable=False, unique=True),
        sa.UniqueConstraint("warehouse_id", "sku_id", name="uq_sku_home"))
    op.create_table("cartons",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False, unique=True),
        sa.Column("sku_id", sa.String(), sa.ForeignKey("skus.id"), nullable=False),
        sa.Column("warehouse_id", sa.String(), sa.ForeignKey("warehouses.id"), nullable=False),
        sa.Column("inbound_line_id", sa.String(), sa.ForeignKey("inbound_lines.id"), nullable=False),
        sa.Column("location_id", sa.String(), sa.ForeignKey("storage_locations.id"), nullable=True),
        sa.Column("balance_id", sa.String(), sa.ForeignKey("inventory_balances.id"), nullable=True),
        sa.Column("outbound_line_id", sa.String(), sa.ForeignKey("outbound_lines.id"), nullable=True),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("inbound_scanned_at", sa.DateTime(), nullable=True),
        sa.Column("inbound_scanned_by", sa.String(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("outbound_scanned_at", sa.DateTime(), nullable=True),
        sa.Column("outbound_scanned_by", sa.String(), sa.ForeignKey("users.id"), nullable=True),
        sa.CheckConstraint("state IN ('expected','received','quarantined','stocked','reserved','issued')", name="ck_carton_state"))
    for column in ["sku_id", "warehouse_id", "inbound_line_id", "balance_id", "outbound_line_id"]:
        op.create_index("ix_cartons_" + column, "cartons", [column])


def downgrade():
    # Refuse destructive downgrade if individual identities have been used.
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM cartons")):
        raise RuntimeError("Cartons exist; preserve identities and use a forward migration")
    op.drop_table("cartons")
    op.drop_table("sku_locations")
    for table in ["outbound_requests", "inbound_requests"]:
        op.drop_column(table, "carton_tracking")
