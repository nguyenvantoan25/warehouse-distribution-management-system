"""Add delivery milestones without backfilling confirmations or changing stock."""
from alembic import op
import sqlalchemy as sa

revision = "20261203_08"
down_revision = "20261203_07"
branch_labels = None
depends_on = None

CHECKS = {
    "ck_delivery_arrival_actor": "(destination_arrived_at IS NULL) = (destination_arrived_by IS NULL)",
    "ck_delivery_delivered_actor": "(delivered_at IS NULL) = (delivered_by IS NULL)",
    "ck_delivery_received_actor": "(received_at IS NULL) = (received_by IS NULL)",
    "ck_delivery_arrival_first": "delivered_at IS NULL OR (destination_arrived_at IS NOT NULL AND delivered_at >= destination_arrived_at)",
    "ck_delivery_received_last": "received_at IS NULL OR (delivered_at IS NOT NULL AND received_at >= delivered_at)",
}


def upgrade():
    with op.batch_alter_table("outbound_requests") as batch:
        for stem in ("destination_arrived", "delivered", "received"):
            batch.add_column(sa.Column(stem + "_at", sa.DateTime(timezone=True), nullable=True))
            batch.add_column(sa.Column(stem + "_by", sa.String(), nullable=True))
            batch.create_foreign_key("fk_outbound_" + stem + "_by", "users", [stem + "_by"], ["id"])
        for name, expression in CHECKS.items():
            batch.create_check_constraint(name, expression)


def downgrade():
    # Confirmed deliveries are business evidence, not disposable schema fields.
    raise RuntimeError("Delivery confirmations require an explicit archival plan before downgrade.")
