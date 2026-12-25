import os
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import select, func, update
from fastapi import HTTPException
from tests.test_access import client, login
from tests.test_workflow import post
from tests.test_racks import database
from tests.test_cartons import prepare, stock, outbound, scan_all
from app.modules.catalog.models import StorageLocation
from app.modules.inventory.models import InventoryBalance, InboundPosting
from app.modules.inventory.carton_models import Carton
from app.modules.inbound.putaway_service import plan_putaway, empty_positions


def locations(client):
    with database() as db:
        db.add_all([StorageLocation(id=f'operational-{i}', warehouse_id='WH', code=f'K01-T01-C{i:03}',
            layout_version=2, rack_row=1, rack_level=1, rack_bay=i, rack_depth=1) for i in (1, 2)])
        db.add(StorageLocation(id='foreign-location', warehouse_id='WH-B', code='FOREIGN'))
        db.commit()


def test_admin_projection_has_only_configuration_and_lock_is_versioned_audited_idempotent(client):
    locations(client)
    admin = login(client, 'admin')
    data = client.get('/api/v1/locations/management').json()
    assert data['layout']['rackType'] == 'single'
    assert all(l['warehouseId'] == 'WH' for l in data['locations'])
    allowed = {'id', 'code', 'warehouseId', 'layoutVersion', 'row', 'level', 'column', 'isBlocked', 'version'}
    assert all(set(l) == allowed and not l['isBlocked'] for l in data['locations'])
    payload = {'version': 1, 'is_blocked': True, 'reason': 'Bảo trì ô kệ'}
    path = '/locations/operational-1/availability'
    revision_before = client.get('/api/v1/realtime/revision').json()['revisions']['catalog']
    result = post(client, admin, path, payload, key='lock-once')
    assert result['isBlocked'] is True and result['version'] == 2
    assert client.get('/api/v1/realtime/revision').json()['revisions']['catalog'] != revision_before
    assert post(client, admin, path, payload, key='lock-once') == result
    post(client, admin, path, payload, 409)
    post(client, admin, '/locations/foreign-location/availability', payload, 404)
    assert client.post('/api/v1'+path, json=payload).status_code == 403
    assert client.post('/api/v1'+path, headers={k:v for k,v in admin.items() if k!='Idempotency-Key'}, json=payload).status_code == 400
    post(client, admin, path, {**payload, 'version': 2, 'reason': ' '}, 422)
    opened = post(client, admin, path, {**payload, 'version': 2, 'is_blocked': False})
    assert not opened['isBlocked'] and opened['version'] == 3
    from app.core.commands import AuditLog
    with database() as db:
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.object_id == 'operational-1', AuditLog.action == 'location.availability')) == 2
    digest = client.get('/api/v1/locations').json()
    assert next(l for l in digest if l['id']=='operational-1')['version'] == 3


@pytest.mark.parametrize('role', ['supplier', 'retailer', 'shipper'])
def test_other_roles_cannot_read_or_mutate_operational_configuration(client, role):
    locations(client)
    headers = login(client, role)
    assert client.get('/api/v1/locations/management').status_code == 403
    post(client, headers, '/locations/operational-1/availability', {'version': 1, 'is_blocked': True, 'reason': 'Không được phép'}, 403)


def test_blocked_slots_are_skipped_and_locking_occupied_slots_does_not_change_cartons_or_prevent_issue(client):
    relation, doc, admin = prepare(client, quantity=2)
    data = client.get('/api/v1/locations/management').json()['locations']
    first = next(l for l in data if l['code']=='K01-T01-C001' and l['layoutVersion']==2)
    post(client, admin, f'/locations/{first["id"]}/availability', {'version': 1, 'is_blocked': True, 'reason': 'Ô bảo trì'})
    doc, values = stock(client, doc, admin)
    assert 'K01-T01-C001' not in [l['code'] for l in doc['lines'][0]['locations']]
    targets = {l['code'] for l in doc['lines'][0]['locations']}
    for location in data:
        if location['code'] in targets:
            post(client, admin, f'/locations/{location["id"]}/availability', {'version': 1, 'is_blocked': True, 'reason': 'Ngừng nhập thêm, vẫn xuất hàng cũ'})
    with database() as db:
        assert db.scalar(select(func.sum(InventoryBalance.on_hand)).where(InventoryBalance.sku_code==relation['sku_code'])) == 2
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.state=='stocked')) == 2
    order, admin = outbound(client, relation['sku_id'], 2)
    order, _ = scan_all(client, order, admin, 'outbound')
    order = post(client, admin, f'/outbound-requests/{order["id"]}/pick', {'version':order['version']})
    order = post(client, admin, f'/outbound-requests/{order["id"]}/pack', {'version':order['version'],'package_count':2})
    task = client.get('/api/v1/pickup-tasks/'+order['taskId']).json()
    task = post(client, admin, f'/pickup-tasks/{task["id"]}/assign', {'version':task['version'],'shipper_id':'shipper'})
    shipper = login(client, 'shipper')
    task = post(client, shipper, f'/pickup-tasks/{task["id"]}/respond', {'version':task['version'],'accepted':True})
    task = post(client, shipper, f'/pickup-tasks/{task["id"]}/arrive', {'version':task['version']})
    for code in values:
        task = post(client, shipper, f'/pickup-tasks/{task["id"]}/scan', {'version':task['version'],'package_code':code})
    task = post(client, shipper, f'/pickup-tasks/{task["id"]}/shipper-confirm', {'version':task['version']})
    admin = login(client,'admin')
    post(client, admin, f'/pickup-tasks/{task["id"]}/warehouse-confirm', {'version':task['version']})
    with database() as db:
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.state=='issued')) == 2
        assert all(l.is_blocked for l in db.scalars(select(StorageLocation).where(StorageLocation.code.in_(targets))))


def test_all_blocked_grade_rolls_back_putaway_and_legacy_manual_also_rejects_locked_location(client):
    _, doc, admin = prepare(client, quantity=1)
    doc, _ = scan_all(client, doc, admin)
    doc = post(client, admin, f'/inbound-requests/{doc["id"]}/receive', {'version':doc['version'], 'lines':[{'line_id':doc['lines'][0]['id'],'good':1,'quarantined':0}]})
    with database() as db:
        db.execute(update(StorageLocation).where(StorageLocation.layout_version==2,StorageLocation.rack_level==1).values(is_blocked=True))
        old=db.get(StorageLocation,'location-a'); old.is_blocked=True; old.rack_row=old.rack_level=old.rack_bay=old.rack_depth=1
        db.commit()
    post(client,admin,f'/inbound-requests/{doc["id"]}/putaway',{'version':doc['version']},409)
    with database() as db:
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 0
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.slot_id.is_not(None))) == 0
        with pytest.raises(HTTPException) as exc:
            plan_putaway(db,'WH',[SimpleNamespace(sku_id='sku-a',good=1,quarantined=0)],'location-a')
        assert exc.value.status_code==409
        with pytest.raises(HTTPException): empty_positions(db,'WH',1,[1])


@pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='PostgreSQL row locks')
def test_concurrent_changes_on_one_version_cannot_both_commit(client):
    locations(client); admin=login(client,'admin')
    def change(index):
        import uuid
        return client.post('/api/v1/locations/operational-1/availability',headers={**admin,'Idempotency-Key':str(uuid.uuid4())},json={'version':1,'is_blocked':True,'reason':f'Bảo trì {index}'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(change,[1,2])) == [200,409]
