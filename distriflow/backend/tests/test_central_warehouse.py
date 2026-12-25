"""Accounts have no warehouse data; configuration and record access stay enforced."""
import importlib.util
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi import HTTPException
from tests.test_access import client, login
from tests.test_racks import database
from app.core.warehouse import central_warehouse
from app.modules.auth.models import User


def test_account_schema_and_api_do_not_have_warehouse_fields(client):
    assert 'warehouse_scope' not in User.__table__.columns
    assert not hasattr(User, 'warehouse_scope')
    headers = login(client, 'admin')
    for path in ['/api/v1/accounts', '/api/v1/directory']:
        data = client.get(path).json()
        users = data['accounts'] if isinstance(data, dict) else data
        assert users
        assert all('warehouseName' not in user and 'warehouse_scope' not in user for user in users)
    assert client.post('/api/v1/accounts/supplier/scope', headers=headers, json={'warehouse_id': 'WH'}).status_code == 410
    assert client.get('/api/v1/warehouses').json()[0]['id'] == 'WH'


def test_ambiguous_missing_and_invalid_global_warehouse_fail_closed(client, monkeypatch):
    monkeypatch.delenv('CENTRAL_WAREHOUSE_ID')
    login(client, 'retailer')
    assert client.get('/api/v1/warehouses').status_code == 503
    monkeypatch.setenv('CENTRAL_WAREHOUSE_ID', 'missing')
    assert client.get('/api/v1/warehouses').status_code == 503


def test_warehouse_is_system_wide_but_organizations_and_tasks_are_still_private(client):
    for name in ['admin', 'supplier', 'retailer']:
        login(client, name)
        assert [w['id'] for w in client.get('/api/v1/warehouses').json()] == ['WH']
    login(client, 'retailer')
    assert 'sku-b' not in [sku['id'] for sku in client.get('/api/v1/skus').json()]
    login(client, 'shipper')
    assert client.get('/api/v1/pickup-tasks/foreign').status_code == 404
    assert client.get('/api/v1/directory').status_code == 403


def migration():
    path = Path(__file__).resolve().parents[1] / 'migrations/versions/20261212_14_remove_user_warehouse.py'
    spec = importlib.util.spec_from_file_location('remove_user_warehouse', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('scope,refused', [('Kho A', False), ('Kho B', True)])
def test_migration_drops_only_the_account_field_or_refuses_foreign_scope(client, scope, refused):
    with database() as db:
        connection = db.connection()
        module = migration()
        module.op = Operations(MigrationContext.configure(connection))
        module.op.add_column('users', sa.Column('warehouse_scope', sa.String(), nullable=False, server_default=''))
        connection.execute(sa.text('UPDATE users SET warehouse_scope = :scope'), {'scope': scope})
        before = {table: connection.execute(sa.text(f'SELECT count(*) FROM {table}')).scalar() for table in ['users', 'warehouses', 'inventory_balances', 'pickup_tasks']}
        if refused:
            with pytest.raises(RuntimeError, match='another warehouse'):
                module.upgrade()
        else:
            module.upgrade()
        assert ('warehouse_scope' in {col['name'] for col in sa.inspect(connection).get_columns('users')}) == refused
        after = {table: connection.execute(sa.text(f'SELECT count(*) FROM {table}')).scalar() for table in before}
        assert after == before
        if not refused:
            module.downgrade()
            assert set(connection.execute(sa.text('SELECT DISTINCT warehouse_scope FROM users')).scalars()) == {'Kho A'}
            module.upgrade()
        db.commit()
