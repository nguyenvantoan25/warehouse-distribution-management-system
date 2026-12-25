"""Scan-only sessions must not inherit admin mutation powers."""
import uuid
import os
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_cartons import prepare, codes
from tests.test_racks import database
from tests.test_workflow import post
from app.core.commands import utcnow
from app.modules.auth.models import AccessSession, User
from app.modules.auth.access import token_hash, COOKIE_NAME
from app.modules.inbound.models import InboundRequest
from app.modules.inventory.models import InventoryBalance, InboundPosting


def scanner(client):
    result = client.post('/api/v1/auth/inbound-scanner-login', json={'username': 'admin', 'password': 'test-password'})
    assert result.status_code == 200, result.text
    assert result.json()['access'] == ['inbound.scan']
    assert result.json()['sessionPurpose'] == 'inbound-scanner'
    return {'X-CSRF-Token': result.json()['csrfToken']}


def test_100_scan_commands_report_0_to_100_without_posting_stock(client):
    _, doc, admin = prepare(client, 100)
    values = codes(client, doc)
    headers = scanner(client)
    listing = client.get('/api/v1/inbound-scanner?limit=1').json()
    assert listing['total'] == 1 and len(listing['items']) == 1
    current = client.get('/api/v1/inbound-scanner/' + doc['id']).json()
    assert current['progress'] == {'scanned': 0, 'total': 100}
    first_body = {'version': current['version'], 'code': values[0]}
    first = post(client, headers, f'/inbound-scanner/{doc["id"]}/scan', first_body, key='mobile-first')
    assert first['progress'] == {'scanned': 1, 'total': 100}
    assert post(client, headers, f'/inbound-scanner/{doc["id"]}/scan', first_body, key='mobile-first') == first
    post(client, headers, f'/inbound-scanner/{doc["id"]}/scan', {'version': first['version'], 'code': values[0]}, 409)
    post(client, headers, f'/inbound-scanner/{doc["id"]}/scan', {'version': first['version'], 'code': 'TH-UNKNOWN'}, 422)
    current = first
    for index, code in enumerate(values[1:], 2):
        current = post(client, headers, f'/inbound-scanner/{doc["id"]}/scan', {'version': current['version'], 'code': code})
        assert current['progress'] == {'scanned': index, 'total': 100}
    assert current['status'] == 'approved' and current['canScan'] is False
    page = client.get(f'/api/v1/inbound-scanner/{doc["id"]}/scans?offset=80&limit=20').json()
    assert page['total'] == 100 and len(page['items']) == 20
    with database() as db:
        assert db.scalar(select(func.sum(InventoryBalance.on_hand))) == 10
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 0
    login(client, 'admin')
    actual = client.get(f'/api/v1/inbound-requests/{doc["id"]}/detail').json()
    assert actual['cartonProgress']['scanned'] == 100
    received = post(client, login(client, 'admin'), f'/inbound-requests/{doc["id"]}/receive', {
        'version': actual['version'], 'lines': [{'line_id': doc['lines'][0]['id'], 'good': 100, 'quarantined': 0}]})
    assert received['status'] == 'received'


@pytest.mark.parametrize('path,method', [
    ('/inventory/availability', 'GET'), ('/accounts', 'GET'), ('/pickup-tasks', 'GET'),
    ('/inbound-requests', 'GET'), ('/outbound-requests', 'GET'),
    ('/inbound-requests/X/receive', 'POST'), ('/inbound-requests/X/putaway', 'POST'),
    ('/inbound-requests/X/review', 'POST'), ('/outbound-requests', 'POST'),
    ('/inventory/rack-map/initialize', 'POST'), ('/inbound-requests/X/scan-carton', 'POST'),
])
def test_mobile_session_cannot_use_admin_or_other_scan_routes(client, path, method):
    headers = scanner(client)
    response = client.request(method, '/api/v1' + path, headers={**headers, 'Idempotency-Key': str(uuid.uuid4())}, json={} if method == 'POST' else None)
    assert response.status_code == 403, response.text
    assert client.get('/api/v1/auth/me').json()['access'] == ['inbound.scan']


@pytest.mark.parametrize('role', ['supplier', 'retailer', 'shipper'])
def test_other_roles_cannot_create_scanner_session(client, role):
    response = client.post('/api/v1/auth/inbound-scanner-login', json={'username': role, 'password': 'test-password'})
    assert response.status_code == 403
    assert client.get('/api/v1/inbound-scanner').status_code == 401


def test_wrong_password_has_no_scanner_session(client):
    assert client.post('/api/v1/auth/inbound-scanner-login', json={'username': 'admin', 'password': 'wrong'}).status_code == 401
    with database() as db:
        assert db.scalar(select(func.count()).select_from(AccessSession)) == 0


def test_scope_csrf_keys_version_conditions_and_expiry(client):
    _, doc, _ = prepare(client, 2)
    values = codes(client, doc)
    with database() as db:
        db.add(InboundRequest(id='foreign-mobile',code='FOREIGN', supplier_id='supplier-a',owner_id=doc['ownerId'],warehouse_id='WH-B',status='approved',carton_tracking=True))
        db.commit()
    headers = scanner(client)
    path = f'/api/v1/inbound-scanner/{doc["id"]}/scan'
    body = {'version': doc['version'], 'code': values[0]}
    assert client.get('/api/v1/inbound-scanner/foreign-mobile').status_code == 404
    assert client.get('/api/v1/inbound-scanner/foreign-mobile/scans').status_code == 404
    assert client.post(path,json=body).status_code == 403
    assert client.post(path,headers=headers,json=body).status_code == 400
    post(client,headers,f'/inbound-scanner/{doc["id"]}/scan',{**body,'condition':'good'},422)
    result = post(client,headers,f'/inbound-scanner/{doc["id"]}/scan',body)
    post(client,headers,f'/inbound-scanner/{doc["id"]}/scan',{'version':doc['version'],'code':values[1]},409)
    assert client.get('/api/v1/inbound-scanner/' + doc['id']).json()['progress']['scanned'] == 1
    with database() as db:
        session = db.get(AccessSession,token_hash(client.cookies.get(COOKIE_NAME)))
        session.expires_at = utcnow().replace(year=2000)
        db.commit()
    assert client.get('/api/v1/inbound-scanner').status_code == 401


def test_unapproved_and_received_documents_cannot_be_scanned_or_relisted(client):
    _, doc, _ = prepare(client, 1)
    value = codes(client,doc)[0]
    with database() as db:
        db.get(InboundRequest,doc['id']).status='submitted'
        db.commit()
    headers=scanner(client)
    assert client.get('/api/v1/inbound-scanner').json()['items'] == []
    post(client,headers,f'/inbound-scanner/{doc["id"]}/scan',{'version':doc['version'],'code':value},409)
    with database() as db:
        db.get(InboundRequest,doc['id']).status='received'
        db.commit()
    post(client,headers,f'/inbound-scanner/{doc["id"]}/scan',{'version':doc['version'],'code':value},409)


def test_revoking_account_or_role_revokes_scan_access(client):
    scanner(client)
    with database() as db:
        db.get(User,'admin').role='RETAILER_OWNER';db.commit()
    assert client.get('/api/v1/inbound-scanner').status_code == 403
    with database() as db:
        db.get(User,'admin').active=False;db.commit()
    assert client.get('/api/v1/inbound-scanner').status_code == 401


@pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='PostgreSQL record locks required')
def test_two_mobile_scanners_cannot_increment_same_version_twice(client):
    _,doc,_=prepare(client,2)
    values=codes(client,doc);headers=scanner(client)
    def send(code):
        return client.post(f'/api/v1/inbound-scanner/{doc["id"]}/scan',headers={**headers,'Idempotency-Key':str(uuid.uuid4())},json={'version':doc['version'],'code':code}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(send,values)) == [200,409]
    assert client.get('/api/v1/inbound-scanner/'+doc['id']).json()['progress']['scanned'] == 1
