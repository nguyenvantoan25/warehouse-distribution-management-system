"""A system-wide warehouse replaces the redundant per-account name."""
import os
from alembic import op
import sqlalchemy as sa

revision = "20261212_14"
down_revision = "20261212_13"
branch_labels = None
depends_on = None


def selected_warehouse(bind):
    rows = bind.execute(sa.text("SELECT id, name FROM warehouses")).mappings().all()
    configured = os.getenv("CENTRAL_WAREHOUSE_ID", "").strip()
    if configured:
        selected = next((row for row in rows if row['id'] == configured), None)
        if selected is None:
            raise RuntimeError("Configured central warehouse does not exist; migration refused")
        # Existing task scopes are name-based. Refuse ambiguous legacy names.
        if sum(row['name'] == selected['name'] for row in rows) != 1:
            raise RuntimeError("Duplicate warehouse names require reconciliation before migration")
        return selected
    if len(rows) > 1:
        raise RuntimeError("Choose CENTRAL_WAREHOUSE_ID before migrating a multi-warehouse database")
    return rows[0] if rows else None


def upgrade():
    bind = op.get_bind()
    selected = selected_warehouse(bind)
    scopes = bind.execute(sa.text("SELECT DISTINCT warehouse_scope FROM users WHERE warehouse_scope <> ''")).scalars().all()
    if any(scope != (selected['name'] if selected else '') for scope in scopes):
        raise RuntimeError("Accounts have another warehouse scope; explicit reconciliation is required, no data was removed")
    op.drop_column("users", "warehouse_scope")


def downgrade():
    # Reconstruct a shared scope, not the removed individual values/blanks.
    selected = selected_warehouse(op.get_bind())
    op.add_column("users", sa.Column("warehouse_scope", sa.String(), nullable=False, server_default=""))
    if selected:
        op.get_bind().execute(sa.text("UPDATE users SET warehouse_scope = :name"), {"name": selected['name']})
    if op.get_bind().dialect.name != "sqlite":
        op.alter_column("users", "warehouse_scope", server_default=None)
