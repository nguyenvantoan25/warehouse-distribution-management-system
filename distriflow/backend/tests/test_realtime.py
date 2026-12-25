import asyncio
import json

import pytest
from sqlalchemy import select, delete

from app.core.database import get_db
from app.main import app
from app.modules.auth.models import User, AccessSession
from app.modules.dispatch.models import PickupTask
from app.modules.inbound.models import InboundRequest
from app.modules.platform import realtime
from tests.test_access import client, login


def revisions(client):
    response = client.get('/api/v1/realtime/revision')
    assert response.status_code == 200, response.text
    return response.json()['revisions']


def test_realtime_requires_a_real_session(client):
    assert client.get('/api/v1/realtime/revision').status_code == 401
    assert client.get('/api/v1/realtime/events').status_code == 401


@pytest.mark.parametrize('role,topics', [
    ('admin', {'catalog', 'inbound', 'outbound', 'inventory', 'tasks', 'shippers', 'accounts'}),
    ('supplier', {'catalog', 'inbound'}),
    ('retailer', {'catalog', 'outbound', 'inventory', 'shippers'}),
    ('shipper', {'tasks'}),
])
def test_topic_permissions_and_stable_private_revisions(client, role, topics):
    login(client, role)
    first = revisions(client)
    assert set(first) == topics
    assert revisions(client) == first
    assert all(len(value) == 64 for value in first.values())
    serialized = json.dumps(first)
    assert not any(value in serialized for value in ['csrfToken', 'password', 'Owner A', 'Kho A', 'assigned'])


@pytest.mark.parametrize('actor', ['admin', 'shipper'])
def test_other_warehouse_and_other_shippers_do_not_change_task_revision(client, actor):
    login(client, actor)
    first = revisions(client)['tasks']
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    task = db.get(PickupTask, 'foreign')
    task.version += 1
    db.commit()
    assert revisions(client)['tasks'] == first
    own = db.get(PickupTask, 'assigned')
    own.version += 1
    db.commit()
    assert revisions(client)['tasks'] != first
    generator.close()


def test_supplier_submission_invalidates_admin_without_sending_document_details(client):
    login(client, 'admin')
    before = revisions(client)['inbound']
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    db.add(InboundRequest(code='REALTIME-TEST', supplier_id='supplier-a', owner_id='retailer-a', warehouse_id='WH'))
    db.commit()
    assert revisions(client)['inbound'] != before
    generator.close()


def test_live_stream_emits_changes_and_stops_immediately_after_session_revocation(client, monkeypatch):
    login(client, 'shipper')
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    session = db.scalar(select(AccessSession).where(AccessSession.user_id == 'shipper'))
    bind, session_hash = db.get_bind(), session.token_hash
    db.close()
    monkeypatch.setattr(realtime, 'INTERVAL_SECONDS', 0)

    class Connected:
        async def is_disconnected(self): return False

    async def scenario():
        events = realtime.stream_events(Connected(), bind, session_hash)
        ready = await anext(events)
        assert 'event: ready' in ready and '"tasks"' in ready
        db.get(PickupTask, 'assigned').version += 1
        db.commit()
        changed = await anext(events)
        assert changed == 'event: change\ndata: {"topics":["tasks"]}\n\n'
        db.execute(delete(AccessSession).where(AccessSession.token_hash == session_hash))
        db.commit()
        assert 'session-ended' in await anext(events)
        with pytest.raises(StopAsyncIteration): await anext(events)
    asyncio.run(scenario())
    generator.close()


def test_sse_endpoint_headers_and_cookie_authentication(client, monkeypatch):
    login(client, 'shipper')
    monkeypatch.setattr(realtime, 'INTERVAL_SECONDS', 0.001)
    monkeypatch.setattr(realtime, 'STREAM_LIFETIME_SECONDS', 0.002)
    response = client.get('/api/v1/realtime/events')
    assert response.status_code == 200
    assert response.headers['content-type'].startswith('text/event-stream')
    assert response.headers['x-accel-buffering'] == 'no'
    assert 'no-store' in response.headers['cache-control']
    assert 'event: ready' in response.text
    assert 'event: reconnect' in response.text


def test_snapshot_rejects_disabled_accounts_even_with_existing_session(client):
    login(client, 'shipper')
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    session_hash = db.scalar(select(AccessSession.token_hash).where(AccessSession.user_id == 'shipper'))
    db.get(User, 'shipper').active = False
    db.commit()
    with pytest.raises(Exception) as error:
        realtime.checked_snapshot(db.get_bind(), session_hash)
    assert error.value.status_code == 401
    generator.close()
