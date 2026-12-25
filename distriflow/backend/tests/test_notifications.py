from contextlib import contextmanager
from datetime import datetime, timedelta
import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from app.main import app
from app.core.database import get_db
from app.core.commands import AuditLog
from app.modules.inbound.models import InboundRequest
from app.modules.platform.notification_models import NotificationRead

PATH = '/api/v1/notifications'


@contextmanager
def database():
    generator = app.dependency_overrides[get_db]()
    try:
        yield next(generator)
    finally:
        generator.close()


def seed(count=1):
    with database() as db:
        db.add_all([
            InboundRequest(id='notice-in', code='NOTICE-IN', supplier_id='supplier-a', owner_id='retailer-a', warehouse_id='WH', status='approved'),
            InboundRequest(id='notice-foreign', code='PRIVATE', supplier_id='supplier-a', owner_id='retailer-a', warehouse_id='WH-B'),
        ])
        db.flush()
        for n in range(count):
            db.add(AuditLog(id=f'notice-{n}', actor_id='admin', object_id='notice-in', action='inbound.review', before={}, after={'password': 'must-not-leak'}, at=datetime(2026, 1, 1) + timedelta(seconds=n)))
        db.add(AuditLog(id='foreign-notice', actor_id='admin', object_id='notice-foreign', action='inbound.review', before={}, after={}))
        db.add(AuditLog(id='secret-action', actor_id='admin', object_id='notice-in', action='directory.password.view', before={}, after={}))
        db.commit()


def test_requires_session_and_csrf(client):
    assert client.get(PATH).status_code == 401
    login(client, 'supplier')
    assert client.post(PATH + '/read', json={'all': True}).status_code == 403


def test_scoped_projection_contains_no_raw_audit_and_paginates(client):
    seed(23)
    login(client, 'supplier')
    response = client.get(PATH)
    assert response.status_code == 200
    assert 'no-store' in response.headers['cache-control']
    body = response.json()
    assert body['total'] == body['unread'] == 23
    assert len(body['items']) == 20
    assert body['items'][0]['id'] == 'notice-22'
    assert body['items'][0]['to'] == '/supplier/inbounds?request=notice-in'
    assert 'must-not-leak' not in response.text and 'PRIVATE' not in response.text
    assert len(client.get(PATH + '?offset=20').json()['items']) == 3


def test_read_is_persistent_idempotent_and_does_not_change_document(client):
    seed()
    headers = login(client, 'supplier')
    for _ in range(2):
        assert client.post(PATH + '/read', headers=headers, json={'ids': ['notice-0']}).status_code == 204
    assert client.get(PATH).json()['unread'] == 0
    login(client, 'supplier')
    assert client.get(PATH).json()['items'][0]['read'] is True
    with database() as db:
        assert db.scalar(select(func.count()).select_from(NotificationRead)) == 1
        assert db.get(InboundRequest, 'notice-in').status == 'approved'
        assert db.get(InboundRequest, 'notice-in').version == 1


def test_read_state_is_account_specific_and_does_not_include_own_events(client):
    seed()
    headers = login(client, 'supplier')
    client.post(PATH + '/read', headers=headers, json={'all': True})
    login(client, 'admin-peer')
    assert client.get(PATH).json()['unread'] == 1
    login(client, 'admin')
    assert client.get(PATH).json()['total'] == 0


@pytest.mark.parametrize('role', ['supplier', 'retailer', 'shipper'])
def test_cannot_mark_hidden_or_unknown_event_read(client, role):
    seed()
    headers = login(client, role)
    assert client.post(PATH + '/read', headers=headers, json={'ids': ['foreign-notice']}).status_code == 404
    assert client.post(PATH + '/read', headers=headers, json={'ids': ['unknown']}).status_code == 404


def test_scope_revocation_hides_previously_read_notifications(client):
    seed()
    headers = login(client, 'supplier')
    client.post(PATH + '/read', headers=headers, json={'all': True})
    from app.modules.catalog.models import PartnerMembership
    with database() as db:
        for membership in db.scalars(select(PartnerMembership).where(PartnerMembership.user_id == 'supplier')):
            db.delete(membership)
        db.commit()
    assert client.get(PATH).json()['total'] == 0
    assert client.post(PATH + '/read', headers=headers, json={'ids': ['notice-0']}).status_code == 404


def test_shipper_assignment_notification_follows_current_assignment(client):
    from app.modules.dispatch.models import PickupTask
    with database() as db:
        db.add(AuditLog(id='assignment-notice', actor_id='admin', object_id='assigned', action='assign', before={}, after={}))
        db.commit()
    login(client, 'shipper')
    assert client.get(PATH).json()['items'][0]['to'] == '/shipper/tasks?task=assigned'
    login(client, 'other')
    assert client.get(PATH).json()['total'] == 0
    with database() as db:
        db.get(PickupTask, 'assigned').shipper_id = 'other'
        db.commit()
    login(client, 'shipper')
    assert client.get(PATH).json()['total'] == 0


def test_all_read_includes_other_pages_and_replay_does_not_add_events(client):
    seed(55)
    headers = login(client, 'supplier')
    for _ in range(2):
        assert client.post(PATH + '/read', headers=headers, json={'all': True}).status_code == 204
    body = client.get(PATH).json()
    assert body['unread'] == 0 and body['total'] == 55
    assert all(item['read'] for item in body['items'])
    assert client.get(PATH + '?limit=1000').status_code == 422
