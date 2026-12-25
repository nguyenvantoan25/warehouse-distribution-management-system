import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_racks import database
from app.setup.synthetic_load import install, Plan, ACTOR
from app.modules.catalog.service import warehouse_owner
from app.modules.catalog.models import Sku, StorageLocation
from app.modules.auth.models import User
from app.modules.inventory.carton_models import Carton
from app.modules.inventory.models import InventoryBalance, InboundPosting, InventoryPosting, BalanceLocation
from app.modules.outbound.models import OutboundRequest
from app.modules.inbound.models import InboundRequest
from app.core.commands import AuditLog

PLAN = Plan(products=10, accounts_per_role=2, extra_inbounds=12, outbounds=28)


def configure(db):
    warehouse_owner(db, db.get(User, 'admin'), create=True)
    db.commit()


def test_additive_dataset_runs_real_transitions_and_replays_without_duplication(client):
    with database() as db:
        configure(db)
        old_hash = db.get(User, 'retailer').password_hash
        old_stock = db.get(InventoryBalance, 'balance-a').on_hand
        result = install(db, 'admin', 'supplier', 'retailer', 'shipper', PLAN)
        assert result['createdAccounts'] == 6
        assert sum(result['inboundStates'].values()) == 22
        assert sum(result['outboundStates'].values()) == 28
        assert set(result['outboundStates']) == {'submitted', 'cancelled', 'approved', 'picked', 'packed', 'handed_over', 'destination_arrived', 'delivered', 'completed'}
        assert result['cartonStates']['issued'] > 0
        assert result['cartonStates']['quarantined'] > 0
        assert install(db, 'admin', 'supplier', 'retailer', 'shipper', PLAN) == result
        assert db.get(User, 'retailer').password_hash == old_hash
        assert db.get(InventoryBalance, 'balance-a').on_hand == old_stock
        assert db.scalar(select(func.count()).select_from(Sku).where(Sku.code.like('TEST-V1-%'))) == 10
        assert db.scalar(select(func.count()).select_from(InboundRequest).where(InboundRequest.code.like('NK-TEST-V1-%'))) == 22
        skus = select(Sku.id).where(Sku.code.like('TEST-V1-%'))
        cartons = db.scalars(select(Carton).where(Carton.sku_id.in_(skus))).all()
        active = [c for c in cartons if c.slot_id]
        assert len({c.slot_id for c in active}) == len(active)
        assert all(db.get(StorageLocation, c.slot_id).rack_level == 6 - db.get(Sku, c.sku_id).storage_grade for c in active)
        assert all(c.slot_id is None and c.location_id for c in cartons if c.state == 'issued')
        for balance in db.scalars(select(InventoryBalance).where(InventoryBalance.sku_code.like('TEST-V1-%'))):
            units = [c for c in cartons if c.balance_id == balance.id and c.state != 'issued']
            assert balance.on_hand == len(units)
            assert balance.reserved == sum(c.state == 'reserved' for c in units)
            assert balance.unavailable == sum(c.state == 'quarantined' for c in units)
        entered = db.scalar(select(func.sum(InboundPosting.quantity)).where(InboundPosting.line_id.in_(select(Carton.inbound_line_id).where(Carton.sku_id.in_(skus)))))
        issued = db.scalar(select(func.sum(InventoryPosting.quantity)).where(InventoryPosting.balance_id.in_(select(InventoryBalance.id).where(InventoryBalance.sku_code.like('TEST-V1-%')))))
        assert entered == 120
        assert issued == result['cartonStates']['issued']
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.actor_id == ACTOR)) > 100
    login(client, 'supplier')
    docs = client.get('/api/v1/inbound-requests').json()
    assert len(docs) > 10
    assert all(d['supplierId'] == 'supplier-a' for d in docs)
    login(client, 'retailer')
    orders = client.get('/api/v1/outbound-requests').json()
    assert all(d['ownerId'] == 'retailer-a' for d in orders)
    assert any(d['status'] == 'completed' for d in orders)
    assert len(client.get('/api/v1/inventory/availability').json()) >= 10
    login(client, 'shipper')
    tasks = client.get('/api/v1/pickup-tasks').json()
    assert all(d['shipperId'] == 'shipper' for d in tasks)
    assert client.get('/api/v1/notifications').json()['total'] > 0


def test_install_rolls_back_entire_batch_on_late_failure(client, monkeypatch):
    from app.setup import synthetic_load
    with database() as db:
        configure(db)
        before = db.scalar(select(func.count()).select_from(User))
        def fail(*args, **kwargs):
            raise ValueError('forced late failure')
        monkeypatch.setattr(synthetic_load.outbound, 'create', fail)
        with pytest.raises(ValueError, match='forced late failure'):
            install(db, 'admin', 'supplier', 'retailer', 'shipper', PLAN)
        assert db.scalar(select(func.count()).select_from(User)) == before
        assert db.scalar(select(func.count()).select_from(Sku).where(Sku.code.like('TEST-V1-%'))) == 0
        assert db.scalar(select(func.count()).select_from(InboundRequest)) == 0
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 0


def test_reserved_prefix_collision_never_overwrites_existing_product(client):
    with database() as db:
        configure(db)
        db.add(Sku(code='TEST-V1-0001', name='Keep this product', owner_id='retailer-a', base_unit='Thùng'))
        db.commit()
        with pytest.raises(ValueError, match='Tiền tố'):
            install(db, 'admin', 'supplier', 'retailer', 'shipper', PLAN)
        assert db.scalar(select(Sku.name).where(Sku.code == 'TEST-V1-0001')) == 'Keep this product'
        assert db.scalar(select(func.count()).select_from(User).where(User.username.like('test.v1.%'))) == 0
