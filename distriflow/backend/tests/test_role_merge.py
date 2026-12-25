"""Role migration changes access only, not account identity or warehouse/business state."""

import importlib.util
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.commands import AuditLog
from app.main import app
from app.modules.auth.access import ROLE_ACCESS
from app.modules.auth.models import User, AccessSession
from app.modules.dispatch.models import PickupTask
from tests.test_access import client, login


def migration_module():
    path = Path(__file__).resolve().parents[1] / "migrations/versions/20261203_07_merge_dispatch_admin.py"
    spec = importlib.util.spec_from_file_location("role_merge", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("active", [True, False])
def test_merge_preserves_accounts_scope_and_tasks_and_revokes_only_legacy_sessions(client, active):
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    user = db.get(User, "admin-peer")
    user.role = "DISPATCH_MANAGER"
    user.active = active
    db.commit()
    before = (user.id, user.username, user.password_hash, user.active, user.deleted_at)
    version = user.version
    task_count = db.scalar(select(func.count()).select_from(PickupTask))
    db.add_all([
        AccessSession(token_hash="legacy-session", user_id=user.id, csrf_token="test", expires_at=datetime.now() + timedelta(hours=1)),
        AccessSession(token_hash="admin-session", user_id="admin", csrf_token="test", expires_at=datetime.now() + timedelta(hours=1)),
    ])
    db.commit()
    module = migration_module()
    with db.get_bind().begin() as connection:
        module.op = Operations(MigrationContext.configure(connection))
        module.upgrade()
        module.upgrade()  # Safe to run again: no duplicate audit or version increment.
    db.expire_all()
    user = db.get(User, "admin-peer")
    assert (user.id, user.username, user.password_hash, user.active, user.deleted_at) == before
    assert user.role == "WAREHOUSE_ADMIN"
    assert user.version == version + 1
    assert db.get(AccessSession, "legacy-session") is None
    assert db.get(AccessSession, "admin-session") is not None
    assert db.scalar(select(func.count()).select_from(PickupTask)) == task_count
    logs = db.scalars(select(AuditLog).where(AuditLog.action == "account.role.merge")).all()
    assert len(logs) == 1
    assert logs[0].before["role"] == "DISPATCH_MANAGER"
    assert logs[0].after["role"] == "WAREHOUSE_ADMIN"
    generator.close()
    if active:
        login(client, "admin-peer")
        profile = client.get("/api/v1/auth/me").json()
        assert profile["role"] == "WAREHOUSE_ADMIN"
        assert "dispatch.assign" in profile["access"]
        assert client.get("/api/v1/accounts").status_code == 200


def test_only_four_roles_remain_and_retired_role_has_no_permissions():
    assert set(ROLE_ACCESS) == {"WAREHOUSE_ADMIN", "SUPPLIER", "RETAILER_OWNER", "SHIPPER"}
    assert ROLE_ACCESS.get("DISPATCH_MANAGER", set()) == set()


def test_merge_cannot_silently_downgrade_role_history():
    with pytest.raises(RuntimeError, match="cannot be automatically reversed"):
        migration_module().downgrade()
