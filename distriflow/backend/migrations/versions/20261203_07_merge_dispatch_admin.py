"""Merge dispatch accounts into warehouse admins without changing their identity or scope."""

from datetime import datetime, timezone
import uuid

from alembic import op
import sqlalchemy as sa

revision = "20261203_07"
down_revision = "20261128_06"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    users = sa.table(
        "users", sa.column("id", sa.String), sa.column("role", sa.String),
        sa.column("version", sa.Integer),
    )
    sessions = sa.table("access_sessions", sa.column("user_id", sa.String))
    audit = sa.table(
        "audit_logs", sa.column("id", sa.String), sa.column("actor_id", sa.String),
        sa.column("object_id", sa.String), sa.column("action", sa.String),
        sa.column("before", sa.JSON), sa.column("after", sa.JSON), sa.column("at", sa.DateTime),
    )
    # Lock only affected accounts. Identity, password, activity and warehouse scope stay unchanged.
    rows = bind.execute(
        sa.select(users.c.id, users.c.version)
        .where(users.c.role == "DISPATCH_MANAGER").with_for_update()
    ).all()
    for user_id, version in rows:
        bind.execute(sessions.delete().where(sessions.c.user_id == user_id))
        bind.execute(users.update().where(users.c.id == user_id).values(
            role="WAREHOUSE_ADMIN", version=version + 1,
        ))
        bind.execute(audit.insert().values(
            id=str(uuid.uuid4()), actor_id="migration:20261203_07", object_id=user_id,
            action="account.role.merge",
            before={"role": "DISPATCH_MANAGER", "version": version},
            after={"role": "WAREHOUSE_ADMIN", "version": version + 1},
            at=datetime.now(timezone.utc).replace(tzinfo=None),
        ))


def downgrade():
    # Historical actions may already have used admin permissions; silently reversing is unsafe.
    raise RuntimeError("Role merge cannot be automatically reversed; review account access explicitly.")
