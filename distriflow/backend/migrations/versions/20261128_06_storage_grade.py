"""Nullable product grade and multi-position receipt postings; preserve existing data."""

from alembic import op
import sqlalchemy as sa

revision = "20261128_06"
down_revision = "20261128_05"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("skus", sa.Column("storage_grade", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_sku_storage_grade", "skus", "storage_grade BETWEEN 1 AND 5"
    )
    op.drop_constraint(
        "inbound_postings_line_id_key", "inbound_postings", type_="unique"
    )
    op.create_unique_constraint(
        "uq_inbound_posting_line_balance", "inbound_postings", ["line_id", "balance_id"]
    )


def downgrade():
    bind = op.get_bind()
    if bind.execute(
        sa.text(
            "SELECT 1 FROM inbound_postings GROUP BY line_id HAVING count(*) > 1 LIMIT 1"
        )
    ).first():
        raise RuntimeError(
            "Cannot downgrade split receipt postings without losing data"
        )
    if bind.execute(
        sa.text("SELECT 1 FROM skus WHERE storage_grade IS NOT NULL LIMIT 1")
    ).first():
        raise RuntimeError("Cannot drop assigned storage grades without losing data")
    op.drop_constraint(
        "uq_inbound_posting_line_balance", "inbound_postings", type_="unique"
    )
    op.create_unique_constraint(
        "inbound_postings_line_id_key", "inbound_postings", ["line_id"]
    )
    op.drop_constraint("ck_sku_storage_grade", "skus", type_="check")
    op.drop_column("skus", "storage_grade")
