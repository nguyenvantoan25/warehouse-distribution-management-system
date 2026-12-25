"""Versioned 10,000 unit slots, preserving existing locations and stock."""
from alembic import op
import sqlalchemy as sa

revision = "20261211_12"
down_revision = "20261211_11"
branch_labels = None
depends_on = None

CHECK = (
    "(rack_row IS NULL AND rack_level IS NULL AND rack_bay IS NULL AND rack_depth IS NULL) OR "
    "(rack_row IS NOT NULL AND rack_level IS NOT NULL AND rack_bay IS NOT NULL AND rack_depth IS NOT NULL "
    "AND rack_depth = 1 AND ((layout_version = 1 AND rack_row BETWEEN 1 AND 8 "
    "AND rack_level BETWEEN 1 AND 10 AND rack_bay BETWEEN 1 AND 10) OR "
    "(layout_version = 2 AND rack_row BETWEEN 1 AND 20 AND rack_level BETWEEN 1 AND 5 "
    "AND rack_bay BETWEEN 1 AND 100)))"
)


def upgrade():
    op.add_column("storage_locations", sa.Column("layout_version", sa.Integer(), nullable=False, server_default="1"))
    op.drop_constraint("uq_storage_rack_coordinate", "storage_locations", type_="unique")
    op.drop_constraint("ck_storage_rack_coordinate", "storage_locations", type_="check")
    op.create_unique_constraint("uq_storage_rack_coordinate", "storage_locations",
        ["warehouse_id", "layout_version", "rack_row", "rack_level", "rack_bay", "rack_depth"])
    op.create_check_constraint("ck_storage_rack_coordinate", "storage_locations", CHECK)
    op.create_check_constraint("ck_storage_layout_version", "storage_locations", "layout_version IN (1, 2)")
    op.add_column("cartons", sa.Column("slot_id", sa.String(), nullable=True))
    op.create_foreign_key("fk_carton_slot", "cartons", "storage_locations", ["slot_id"], ["id"])
    op.create_unique_constraint("uq_carton_slot", "cartons", ["slot_id"])
    op.create_check_constraint("ck_carton_active_slot", "cartons",
        "slot_id IS NULL OR (location_id IS NOT NULL AND location_id = slot_id AND state IN ('stocked','reserved','quarantined'))")


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM storage_locations WHERE layout_version = 2")):
        raise RuntimeError("Unit slots exist; preserve location history and use a forward migration")
    op.drop_constraint("ck_carton_active_slot", "cartons", type_="check")
    op.drop_constraint("uq_carton_slot", "cartons", type_="unique")
    op.drop_constraint("fk_carton_slot", "cartons", type_="foreignkey")
    op.drop_column("cartons", "slot_id")
    op.drop_constraint("ck_storage_layout_version", "storage_locations", type_="check")
    op.drop_constraint("ck_storage_rack_coordinate", "storage_locations", type_="check")
    op.drop_constraint("uq_storage_rack_coordinate", "storage_locations", type_="unique")
    op.create_unique_constraint("uq_storage_rack_coordinate", "storage_locations",
        ["warehouse_id", "rack_row", "rack_level", "rack_bay", "rack_depth"])
    op.drop_column("storage_locations", "layout_version")
    from importlib import import_module
    op.create_check_constraint("ck_storage_rack_coordinate", "storage_locations",
        import_module("migrations.versions.20261126_03_single_racks").SINGLE_CHECK)
