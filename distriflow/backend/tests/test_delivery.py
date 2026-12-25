"""Delivery completion is distinct from stock issue at the warehouse."""
import uuid
import pytest
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.commands import AuditLog
from app.main import app
from app.modules.inventory.models import InventoryPosting
from app.modules.auth.models import User
from tests.test_access import client, login
from tests.test_workflow import post, totals


def packed(client):
    headers = login(client, "retailer")
    document = post(client, headers, "/outbound-requests", {
        "owner_id": "retailer-a", "warehouse_id": "WH",
        "lines": [{"sku_id": "sku-a", "quantity": 2}],
    }, 201)
    headers = login(client, "admin")
    for action in ["approve", "pick", "pack"]:
        document = post(client, headers, f'/outbound-requests/{document["id"]}/{action}', {
            "version": document["version"], **({"package_count": 1} if action == "pack" else {}),
        })
    task = client.get('/api/v1/pickup-tasks/' + document['taskId']).json()
    task = post(client, headers, f'/pickup-tasks/{task["id"]}/assign', {"version": task["version"], "shipper_id": "shipper"})
    return document, task


def handover(client):
    document, task = packed(client)
    headers = login(client, "shipper")
    for action, extra in [("respond", {"accepted": True}), ("arrive", {}), ("scan", {"package_code": task["packages"][0]}), ("shipper-confirm", {})]:
        task = post(client, headers, f'/pickup-tasks/{task["id"]}/{action}', {"version": task["version"], **extra})
    headers = login(client, "admin")
    task = post(client, headers, f'/pickup-tasks/{task["id"]}/warehouse-confirm', {"version": task["version"]})
    document = next(d for d in client.get('/api/v1/outbound-requests').json() if d['id'] == document['id'])
    return document, task


def document(client, doc):
    return next(d for d in client.get('/api/v1/outbound-requests').json() if d['id'] == doc['id'])


def test_ordered_delivery_requires_shipper_and_actual_retailer_and_never_reissues_stock(client):
    doc, task = handover(client)
    assert doc['status'] == task['status'] == 'handed_over'
    assert doc['delivery']['receivedAt'] is None
    stock = totals(client)
    assert stock['onHand'] == 8
    headers = login(client, 'retailer')
    post(client, headers, f'/outbound-requests/{doc["id"]}/confirm-receipt', {'version': doc['version']}, 409)
    headers = login(client, 'shipper')
    post(client, headers, f'/pickup-tasks/{task["id"]}/delivery-confirm', {'version': task['version']}, 409)
    for action, expected in [('destination-arrive', 'destination_arrived'), ('delivery-confirm', 'delivered')]:
        payload, key = {'version': task['version']}, str(uuid.uuid4())
        task = post(client, headers, f'/pickup-tasks/{task["id"]}/{action}', payload, key=key)
        assert task['status'] == expected
        assert post(client, headers, f'/pickup-tasks/{task["id"]}/{action}', payload, key=key) == task
        post(client, headers, f'/pickup-tasks/{task["id"]}/{action}', payload, 409)
    assert task['destinationName'] == 'Owner A'
    assert task['delivery']['arrivedBy'] == task['delivery']['deliveredBy'] == 'shipper'
    assert task['delivery']['receivedAt'] is None
    assert client.get(f'/api/v1/pickup-tasks/{task["id"]}/receipt').status_code == 200
    headers = login(client, 'retailer-b')
    post(client, headers, f'/outbound-requests/{doc["id"]}/confirm-receipt', {'version': doc['version'] + 2}, 404)
    headers = login(client, 'retailer')
    doc = document(client, doc)
    post(client, headers, f'/outbound-requests/{doc["id"]}/confirm-receipt', {'version': doc['version'] - 1}, 409)
    payload, key = {'version': doc['version']}, str(uuid.uuid4())
    result = post(client, headers, f'/outbound-requests/{doc["id"]}/confirm-receipt', payload, key=key)
    assert result['status'] == 'completed'
    assert result['delivery']['receivedBy'] == 'retailer'
    assert post(client, headers, f'/outbound-requests/{doc["id"]}/confirm-receipt', payload, key=key) == result
    post(client, headers, f'/outbound-requests/{doc["id"]}/confirm-receipt', payload, 409)
    login(client, 'admin')
    assert totals(client) == stock
    assert client.get(f'/api/v1/pickup-tasks/{task["id"]}').json()['status'] == 'completed'
    generator = app.dependency_overrides[get_db]()
    with next(generator) as db:
        assert db.scalar(select(func.sum(InventoryPosting.quantity)).where(InventoryPosting.task_id == task['id'])) == 2
        actions = db.scalars(select(AuditLog.action).where(AuditLog.action.like('delivery.%'))).all()
        assert sorted(actions) == ['delivery.confirm-receipt', 'delivery.delivery-confirm', 'delivery.destination-arrive']
    generator.close()


@pytest.mark.parametrize('role', ['admin', 'supplier', 'retailer'])
def test_only_assigned_shipper_can_record_delivery(client, role):
    doc, task = handover(client)
    headers = login(client, role)
    for action in ['destination-arrive', 'delivery-confirm']:
        post(client, headers, f'/pickup-tasks/{task["id"]}/{action}', {'version': task['version']}, 403)
    headers = login(client, 'other')
    post(client, headers, f'/pickup-tasks/{task["id"]}/destination-arrive', {'version': task['version']}, 404)


@pytest.mark.parametrize('role', ['admin', 'supplier', 'shipper'])
def test_no_other_role_can_confirm_retailer_receipt(client, role):
    doc, task = handover(client)
    headers = login(client, role)
    post(client, headers, f'/outbound-requests/{doc["id"]}/confirm-receipt', {'version': doc['version']}, 403)


def test_no_delivery_before_warehouse_handover_or_with_revoked_session(client):
    doc, task = packed(client)
    headers = login(client, 'shipper')
    post(client, headers, f'/pickup-tasks/{task["id"]}/destination-arrive', {'version': task['version']}, 409)
    generator = app.dependency_overrides[get_db]()
    with next(generator) as db:
        db.get(User, 'shipper').active = False
        db.commit()
    generator.close()
    post(client, headers, f'/pickup-tasks/{task["id"]}/destination-arrive', {'version': task['version']}, 401)


def test_concurrent_delivery_retry_records_one_transition(client):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import Session
    from app.modules.delivery.service import shipper_command
    from app.core.schemas import VersionedCommand

    doc, task = handover(client)
    generator = app.dependency_overrides[get_db]()
    with next(generator) as db:
        engine = db.get_bind()
        if engine.dialect.name != 'postgresql':
            generator.close()
            pytest.skip('Concurrent row locks require PostgreSQL')
    generator.close()
    barrier = Barrier(2)
    key = str(uuid.uuid4())

    def arrive(_):
        with Session(engine) as db:
            user = db.get(User, 'shipper')
            barrier.wait(timeout=10)
            return shipper_command(db, user, task['id'], key, VersionedCommand(version=task['version']), 'destination-arrive')

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(arrive, range(2)))
    assert results[0] == results[1]
    assert results[0]['version'] == task['version'] + 1
    generator = app.dependency_overrides[get_db]()
    with next(generator) as db:
        assert db.scalar(select(func.count(AuditLog.id)).where(AuditLog.action == 'delivery.destination-arrive')) == 1
    generator.close()
