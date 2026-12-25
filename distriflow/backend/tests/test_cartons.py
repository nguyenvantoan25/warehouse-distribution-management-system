import uuid
import os
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_racks import database
from tests.test_workflow import post
from app.modules.inventory.carton_models import Carton, SkuLocation
from app.modules.inventory.models import InventoryBalance, InventoryPosting


def prepare(client, quantity=3, grade=5, name="Thùng thử"):
    admin = login(client, "admin")
    relation = post(client, admin, "/supply-relationships/by-code", {
        "supplier_id": "supplier-a", "product_name": name, "storage_grade": grade,
    }, 201)
    post(client, admin, "/inventory/rack-map/initialize", {"warehouse_id": "WH", "total_positions": 10000})
    supplier = login(client, "supplier")
    doc = post(client, supplier, "/inbound-requests/from-supplier", {"lines": [{"sku_id": relation["sku_id"], "quantity": quantity}]}, 201)
    admin = login(client, "admin")
    doc = post(client, admin, f'/inbound-requests/{doc["id"]}/review', {"version": doc["version"], "accepted": True})
    return relation, doc, admin


def codes(client, doc, kind="inbound"):
    result = []
    offset = 0
    while True:
        data = client.get(f'/api/v1/{kind}-requests/{doc["id"]}/cartons?offset={offset}&limit=100').json()
        result.extend(row["code"] for row in data["items"])
        if len(result) >= data["total"]:
            return result
        offset += 100


def scan_all(client, doc, headers, kind="inbound", quarantine=0):
    values = codes(client, doc, kind)
    for index, code in enumerate(values):
        doc = post(client, headers, f'/{kind}-requests/{doc["id"]}/scan-carton', {
            "version": doc["version"], "code": code, "condition": "quarantined" if index < quarantine else "good"})
    return doc, values


def stock(client, doc, headers, quarantine=0):
    doc, values = scan_all(client, doc, headers, quarantine=quarantine)
    doc = post(client, headers, f'/inbound-requests/{doc["id"]}/receive', {
        "version": doc["version"], "lines": [{"line_id": doc["lines"][0]["id"], "good": len(values) - quarantine, "quarantined": quarantine}],
        "note": "Hàng cách ly" if quarantine else ""})
    doc = post(client, headers, f'/inbound-requests/{doc["id"]}/putaway', {"version": doc["version"]})
    return doc, values


def outbound(client, sku_id, quantity):
    retailer = login(client, "retailer")
    doc = post(client, retailer, "/outbound-requests", {"owner_id": "retailer-a", "warehouse_id": "WH", "lines": [{"sku_id": sku_id, "quantity": quantity}]}, 201)
    admin = login(client, "admin")
    return post(client, admin, f'/outbound-requests/{doc["id"]}/approve', {"version": doc["version"]}), admin


def test_100_cartons_require_100_inbound_and_outbound_scans_and_issue_once(client):
    relation, doc, admin = prepare(client, 100)
    values = codes(client, doc)
    assert len(set(values)) == 100
    assert all(code.startswith("TH-") for code in values)
    receive = {"version": doc["version"], "lines": [{"line_id": doc["lines"][0]["id"], "good": 100, "quarantined": 0}]}
    post(client, admin, f'/inbound-requests/{doc["id"]}/receive', receive, 409)
    payload = {"version": doc["version"], "code": values[0]}
    first = post(client, admin, f'/inbound-requests/{doc["id"]}/scan-carton', payload, key="first-carton")
    assert post(client, admin, f'/inbound-requests/{doc["id"]}/scan-carton', payload, key="first-carton") == first
    post(client, admin, f'/inbound-requests/{doc["id"]}/scan-carton', {"version": first["version"], "code": values[0]}, 409)
    post(client, admin, f'/inbound-requests/{doc["id"]}/scan-carton', {"version": first["version"], "code": "TH-UNKNOWN"}, 422)
    doc = first
    for code in values[1:]:
        doc = post(client, admin, f'/inbound-requests/{doc["id"]}/scan-carton', {"version": doc["version"], "code": code})
    assert doc["cartonProgress"] == {"total": 100, "scanned": 100}
    with database() as db:
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.balance_id.is_not(None))) == 0
    doc = post(client, admin, f'/inbound-requests/{doc["id"]}/receive', {**receive, "version": doc["version"]})
    doc = post(client, admin, f'/inbound-requests/{doc["id"]}/putaway', {"version": doc["version"]})
    assert len(doc["lines"][0]["locations"]) == 100
    old_locations = {p['code'] for p in doc['lines'][0]['locations']}
    assert all(p['quantity'] == 1 for p in doc['lines'][0]['locations'])
    order, admin = outbound(client, relation["sku_id"], 100)
    post(client, admin, f'/outbound-requests/{order["id"]}/pick', {"version": order["version"]}, 409)
    order, issued_codes = scan_all(client, order, admin, "outbound")
    assert set(values) == set(issued_codes)
    order = post(client, admin, f'/outbound-requests/{order["id"]}/pick', {"version": order["version"]})
    post(client, admin, f'/outbound-requests/{order["id"]}/pack', {"version": order["version"], "package_count": 1}, 422)
    order = post(client, admin, f'/outbound-requests/{order["id"]}/pack', {"version": order["version"], "package_count": 100})
    task = client.get('/api/v1/pickup-tasks/' + order['taskId']).json()
    assert set(task["packages"]) == set(values)
    task = post(client, admin, f'/pickup-tasks/{task["id"]}/assign', {"version": task["version"], "shipper_id": "shipper"})
    shipper = login(client, "shipper")
    for action, extra in [("respond", {"accepted": True}), ("arrive", {})]:
        task = post(client, shipper, f'/pickup-tasks/{task["id"]}/{action}', {"version": task["version"], **extra})
    for code in values:
        task = post(client, shipper, f'/pickup-tasks/{task["id"]}/scan', {"version": task["version"], "package_code": code})
    task = post(client, shipper, f'/pickup-tasks/{task["id"]}/shipper-confirm', {"version": task["version"]})
    admin = login(client, "admin")
    with database() as db:
        assert db.scalar(select(func.sum(InventoryBalance.on_hand)).where(InventoryBalance.sku_code == relation['sku_code'])) == 100
    payload = {"version": task["version"]}
    result = post(client, admin, f'/pickup-tasks/{task["id"]}/warehouse-confirm', payload, key="issue100")
    assert post(client, admin, f'/pickup-tasks/{task["id"]}/warehouse-confirm', payload, key="issue100") == result
    with database() as db:
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.state == "issued")) == 100
        assert db.scalar(select(func.sum(InventoryPosting.quantity)).where(InventoryPosting.task_id == task["id"])) == 100
        issued = db.scalars(select(Carton).where(Carton.state == 'issued')).all()
        assert all(c.slot_id is None and c.location_id is not None for c in issued)
        history = {c.id: c.location_id for c in issued}
    _, incoming, admin = prepare(client, 1, name='Thùng sau xuất')
    incoming, _ = stock(client, incoming, admin)
    assert incoming['lines'][0]['locations'][0]['code'] in old_locations
    with database() as db:
        assert all(db.get(Carton, carton_id).location_id == loc for carton_id, loc in history.items())


def test_same_sku_uses_distinct_unit_slots_across_receipts(client):
    relation, doc, admin = prepare(client, 2)
    first, _ = stock(client, doc, admin)
    supplier = login(client, "supplier")
    other = post(client, supplier, "/inbound-requests/from-supplier", {"lines": [{"sku_id": relation["sku_id"], "quantity": 2}]}, 201)
    admin = login(client, "admin")
    other = post(client, admin, f'/inbound-requests/{other["id"]}/review', {"version": other["version"]})
    second, _ = stock(client, other, admin)
    placements = first["lines"][0]["locations"] + second["lines"][0]["locations"]
    assert len({p["code"] for p in placements}) == 4
    assert all(p["quantity"] == 1 for p in placements)
    with database() as db:
        assert db.scalar(select(func.count()).select_from(SkuLocation)) == 0
        cartons = db.scalars(select(Carton).where(Carton.sku_id == relation["sku_id"])).all()
        assert len({c.slot_id for c in cartons}) == 4
        assert all(c.location_id == c.slot_id and c.state == "stocked" for c in cartons)


def test_quarantine_codes_not_allocated_and_cancel_releases_serials(client):
    relation, doc, admin = prepare(client, 3, grade=1)
    doc, values = stock(client, doc, admin, quarantine=1)
    assert '-T05-' in doc['lines'][0]['locations'][0]['code']
    order, admin = outbound(client, relation['sku_id'], 2)
    selected = codes(client, order, 'outbound')
    assert values[0] not in selected
    post(client, admin, f'/outbound-requests/{order["id"]}/scan-carton', {'version': order['version'], 'code': selected[0], 'condition': 'quarantined'}, 422)
    cancelled = post(client, admin, f'/outbound-requests/{order["id"]}/cancel', {'version': order['version']})
    assert cancelled['status'] == 'cancelled'
    with database() as db:
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.state == 'stocked')) == 2


@pytest.mark.parametrize('role', ['supplier', 'retailer', 'shipper'])
def test_roles_cannot_confirm_carton_scans(client, role):
    _, doc, admin = prepare(client, 1)
    value = codes(client, doc)[0]
    post(client, login(client, role), f'/inbound-requests/{doc["id"]}/scan-carton', {'version': doc['version'], 'code': value}, 403)


def test_carton_pages_permissions_csrf_and_no_implicit_legacy_identity(client):
    _, doc, admin = prepare(client, 101)
    response = client.get(f'/api/v1/inbound-requests/{doc["id"]}/cartons?offset=100&limit=100').json()
    assert response['total'] == 101 and len(response['items']) == 1
    code = response['items'][0]['code']
    assert client.post(f'/api/v1/inbound-requests/{doc["id"]}/scan-carton', json={'version': doc['version'], 'code': code}).status_code == 403
    assert client.post(f'/api/v1/inbound-requests/{doc["id"]}/scan-carton', headers={k: v for k, v in admin.items() if k != 'Idempotency-Key'}, json={'version': doc['version'], 'code': code}).status_code == 400
    login(client, 'retailer')
    assert client.get(f'/api/v1/inbound-requests/{doc["id"]}/cartons').status_code == 403
    available = client.get('/api/v1/inventory/availability').json()
    assert all(row['available'] == 0 for row in available)


def test_two_products_never_share_a_location_and_hold_release_tracks_units(client):
    first, doc, admin = prepare(client, 3)
    doc, _ = stock(client, doc, admin)
    second, other, admin = prepare(client, 1, name='Chủng thứ hai')
    other, _ = stock(client, other, admin)
    assert doc['lines'][0]['locations'][0]['code'] != other['lines'][0]['locations'][0]['code']
    with database() as db:
        balance_id = db.scalar(select(InventoryBalance.id).where(InventoryBalance.sku_code == first['sku_code']))
    # Public aggregate hold command must also transition the individual identities.
    from app.modules.inventory.service import hold_stock
    from app.modules.inventory.schemas import HoldCommand
    from app.modules.auth.models import User
    with database() as db:
        user = db.get(User, 'admin')
        _, _, apply = hold_stock(db, user, HoldCommand(balance_id=balance_id, quantity=1, release=False, reason='Kiểm tra'))
        apply(); db.commit()
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.balance_id == balance_id, Carton.state == 'quarantined')) == 1
        _, _, apply = hold_stock(db, user, HoldCommand(balance_id=balance_id, quantity=1, release=True, reason='Đã kiểm tra'))
        apply(); db.commit()
        assert db.scalar(select(func.count()).select_from(Carton).where(Carton.balance_id == balance_id, Carton.state == 'stocked')) == 1


@pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='Requires PostgreSQL row locks')
def test_simultaneous_scans_cannot_overcount_and_putaways_use_different_unit_slots(client):
    relation, doc, admin = prepare(client, 2)
    values = codes(client, doc)
    def scan_once(code):
        return client.post(f'/api/v1/inbound-requests/{doc["id"]}/scan-carton', headers={**admin, 'Idempotency-Key': str(uuid.uuid4())},
                           json={'version': doc['version'], 'code': code}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(scan_once, values))
    assert sorted(statuses) == [200, 409]
    latest = client.get(f'/api/v1/inbound-requests/{doc["id"]}/detail').json()
    assert latest['cartonProgress']['scanned'] == 1
    missing = next(item['code'] for item in client.get(f'/api/v1/inbound-requests/{doc["id"]}/cartons').json()['items'] if not item['scanned'])
    latest = post(client, admin, f'/inbound-requests/{doc["id"]}/scan-carton', {'version': latest['version'], 'code': missing})
    first = post(client, admin, f'/inbound-requests/{doc["id"]}/receive', {'version': latest['version'], 'lines': [{'line_id': doc['lines'][0]['id'], 'good': 2, 'quarantined': 0}]})
    supplier = login(client, 'supplier')
    second = post(client, supplier, '/inbound-requests/from-supplier', {'lines': [{'sku_id': relation['sku_id'], 'quantity': 1}]}, 201)
    admin = login(client, 'admin')
    second = post(client, admin, f'/inbound-requests/{second["id"]}/review', {'version': second['version']})
    second, _ = scan_all(client, second, admin)
    second = post(client, admin, f'/inbound-requests/{second["id"]}/receive', {'version': second['version'], 'lines': [{'line_id': second['lines'][0]['id'], 'good': 1, 'quarantined': 0}]})
    def put(doc):
        response = client.post(f'/api/v1/inbound-requests/{doc["id"]}/putaway', headers={**admin, 'Idempotency-Key': str(uuid.uuid4())}, json={'version': doc['version']})
        assert response.status_code == 200, response.text
        return response.json()['lines'][0]['locations'][0]['code']
    with ThreadPoolExecutor(max_workers=2) as pool:
        destinations = list(pool.map(put, [first, second]))
    assert len(set(destinations)) == 2
    with database() as db:
        assert db.scalar(select(func.count()).select_from(SkuLocation).where(SkuLocation.sku_id == relation['sku_id'])) == 0
