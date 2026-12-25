"""Unit-slot invariants, no silent legacy conversion, and whole-receipt atomicity."""
import pytest
from sqlalchemy import select, func, delete
from sqlalchemy.exc import IntegrityError
from tests.test_access import client, login
from tests.test_cartons import prepare, stock, scan_all
from tests.test_racks import database
from tests.test_workflow import post
from app.modules.catalog.models import StorageLocation
from app.modules.inventory.carton_models import Carton
from app.modules.inventory.models import InventoryBalance, InboundPosting


@pytest.mark.parametrize('grade', [1, 2, 3, 4, 5])
def test_one_carton_one_slot_at_grade_level(client, grade):
    relation, doc, admin = prepare(client, 3, grade=grade)
    doc, _ = stock(client, doc, admin, quarantine=1)
    with database() as db:
        cartons = db.scalars(select(Carton).where(Carton.sku_id == relation['sku_id'])).all()
        assert len({c.slot_id for c in cartons}) == 3
        for c in cartons:
            location = db.get(StorageLocation, c.slot_id)
            balance = db.get(InventoryBalance, c.balance_id)
            assert location.layout_version == 2 and location.rack_level == 6 - grade
            assert balance.on_hand == 1
            assert balance.unavailable == (c.state == 'quarantined')
        assert db.get(InventoryBalance, 'balance-a').on_hand == 10
        assert db.get(StorageLocation, 'location-a').code == 'A-01'
    rack = client.get('/api/v1/inventory/rack-map').json()
    assert len(rack['locations']) == 10000
    occupied = [l for l in rack['locations'] if l['items']]
    assert len(occupied) == 3 and all(l['carton']['code'].startswith('TH-') for l in occupied)
    assert rack['unmappedBalanceCount'] == 1


def test_shortage_does_not_partially_post_or_place_cartons(client):
    _, doc, admin = prepare(client, 3)
    with database() as db:
        keep = select(StorageLocation.id).where(StorageLocation.layout_version == 2,
            StorageLocation.rack_level == 1).order_by(StorageLocation.code).limit(2)
        db.execute(delete(StorageLocation).where(StorageLocation.layout_version == 2,
            StorageLocation.rack_level == 1, StorageLocation.id.not_in(keep)))
        db.commit()
    doc, codes = scan_all(client, doc, admin)
    doc = post(client, admin, f'/inbound-requests/{doc["id"]}/receive', {'version': doc['version'],
        'lines': [{'line_id': doc['lines'][0]['id'], 'good': 3, 'quarantined': 0}]})
    post(client, admin, f'/inbound-requests/{doc["id"]}/putaway', {'version': doc['version']}, 409)
    with database() as db:
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 0
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.slot_id.is_not(None))) == 0
        assert db.scalar(select(func.sum(InventoryBalance.on_hand))) == 10


def test_active_slot_unique_and_legacy_coordinates_preserved(client):
    _, doc, admin = prepare(client, 2)
    stock(client, doc, admin)
    with database() as db:
        cartons = db.scalars(select(Carton).order_by(Carton.code)).all()
        cartons[1].slot_id = cartons[1].location_id = cartons[0].slot_id
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
        db.add(StorageLocation(id='legacy-address', warehouse_id='WH', code='H01-T01-C01',
            rack_row=1, rack_level=1, rack_bay=1, rack_depth=1))
        db.commit()
        assert db.scalar(select(func.count()).select_from(StorageLocation).where(
            StorageLocation.rack_row == 1, StorageLocation.rack_level == 1, StorageLocation.rack_bay == 1)) == 2
    rack = client.get('/api/v1/inventory/rack-map').json()
    assert len(rack['locations']) == 10000 and rack['otherLocationCount'] == 2


@pytest.mark.parametrize('row,level,column', [(21, 1, 1), (1, 6, 1), (1, 1, 101), (1, None, 1)])
def test_database_bounds_the_new_unit_layout(client, row, level, column):
    with database() as db:
        db.add(StorageLocation(warehouse_id='WH', code='INVALID-UNIT-SLOT', layout_version=2,
            rack_row=row, rack_level=level, rack_bay=column, rack_depth=1))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_postgres_migration_keeps_legacy_stock_and_addresses(client, monkeypatch):
    """Reconstruct revision 11 only in the fixture's disposable PostgreSQL schema."""
    import importlib
    from sqlalchemy import text
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from app.modules.inventory.models import BalanceLocation
    migration = importlib.import_module('migrations.versions.20261211_12_unit_slots')
    old = importlib.import_module('migrations.versions.20261126_03_single_racks')
    with database() as db:
        if db.get_bind().dialect.name != 'postgresql':
            pytest.skip('DDL preservation test requires PostgreSQL')
        assert db.scalar(text('select current_schema()')).startswith('test_')
        db.add(BalanceLocation(balance_id='balance-a', location_id='location-a'))
        db.flush()
        op = Operations(MigrationContext.configure(db.connection()))
        op.drop_column('cartons', 'slot_id')
        op.drop_constraint('ck_storage_rack_coordinate', 'storage_locations', type_='check')
        op.drop_constraint('uq_storage_rack_coordinate', 'storage_locations', type_='unique')
        op.drop_constraint('ck_storage_layout_version', 'storage_locations', type_='check')
        op.drop_column('storage_locations', 'layout_version')
        op.create_unique_constraint('uq_storage_rack_coordinate', 'storage_locations', old.COORDINATES)
        op.create_check_constraint('ck_storage_rack_coordinate', 'storage_locations', old.SINGLE_CHECK)
        monkeypatch.setattr(migration, 'op', op)
        migration.upgrade()
        db.expire_all()
        assert db.get(StorageLocation, 'location-a').layout_version == 1
        assert db.get(StorageLocation, 'location-a').code == 'A-01'
        assert db.get(BalanceLocation, 'balance-a').location_id == 'location-a'
        assert db.get(InventoryBalance, 'balance-a').on_hand == 10
        assert db.scalar(select(func.count()).select_from(Carton)) == 0
