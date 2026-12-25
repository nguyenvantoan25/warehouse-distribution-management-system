from sqlalchemy import select
from tests.test_access import client, login
from tests.test_directory import body, post, PATH
from tests.test_racks import database
from app.core.commands import AuditLog


def test_details_use_actual_audit_times_and_never_return_secrets(client):
    headers = login(client, 'admin')
    old = client.get(PATH + '/shipper')
    assert old.status_code == 200
    assert old.json()['createdAt'] is None and old.json()['updatedAt'] is None
    created = post(client, headers, PATH, body('SHIPPER'), 201).json()
    detail = client.get(PATH + '/' + created['id'])
    assert detail.status_code == 200
    assert detail.headers['cache-control'] == 'no-store, private'
    account = detail.json()
    assert account['role'] == 'SHIPPER'
    assert not {'password', 'password_hash', 'password_ciphertext', 'warehouseName'} & account.keys()
    with database() as db:
        event = db.scalar(select(AuditLog).where(AuditLog.object_id == created['id'], AuditLog.action == 'directory.create'))
        assert account['createdAt'] == account['updatedAt'] == event.at.isoformat() + 'Z'
    updated = post(client, headers, PATH + '/' + created['id'] + '/update', {
        'version': created['version'], 'name': 'Tên cập nhật', 'username': created['username'],
    }).json()
    account = client.get(PATH + '/' + created['id']).json()
    assert account['name'] == 'Tên cập nhật'
    assert account['createdAt'] != account['updatedAt']
    assert account['updatedAt'] > account['createdAt']
    post(client, headers, PATH + '/' + created['id'] + '/delete', {'version': updated['version']})
    assert client.get(PATH + '/' + created['id']).status_code == 404


def test_account_detail_is_admin_only_and_not_an_admin_password_lookup(client):
    assert client.get(PATH + '/shipper').status_code == 401
    for name in ['supplier', 'retailer', 'shipper']:
        login(client, name)
        assert client.get(PATH + '/shipper').status_code == 403
    login(client, 'admin')
    assert client.get(PATH + '/admin').status_code == 404
    assert client.get(PATH + '/not-found').status_code == 404
