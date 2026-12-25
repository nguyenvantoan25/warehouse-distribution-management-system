from tests.test_access import client, login
from tests.test_workflow import post


def test_existing_central_warehouse_cannot_be_recreated_from_account(client):
    headers = login(client, 'admin')
    post(client, headers, '/warehouses', {'name': 'Không tạo thêm kho'}, 409)
    assert [w['id'] for w in client.get('/api/v1/warehouses').json()] == ['WH']


def test_retired_account_scope_never_changes_memberships(client):
    login(client, 'retailer')
    assert client.get('/api/v1/accounts').status_code == 403
    headers = login(client, 'admin')
    before = client.get('/api/v1/accounts').json()
    post(client, headers, '/accounts/supplier/scope', {'warehouse_id': 'WH-B', 'organization_id': 'retailer-a'}, 410)
    assert client.get('/api/v1/accounts').json() == before
