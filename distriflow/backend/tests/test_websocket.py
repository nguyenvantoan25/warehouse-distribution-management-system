import os

import pytest
from sqlalchemy import select, event
from starlette.websockets import WebSocketDisconnect

from app.core.database import get_db
from app.main import app
from app.modules.auth.models import User
from app.modules.dispatch.models import PickupTask
from app.modules.platform import realtime
from tests.test_access import client, login
from tests.test_realtime import revisions

ORIGIN = {'origin': 'http://127.0.0.1:5173'}


@pytest.mark.parametrize('origin', [None, 'https://untrusted.example', 'null', 'http://127.0.0.1:5173.evil.example'])
def test_ws_rejects_missing_or_cross_site_origin_even_with_cookie(client, origin):
    login(client, 'admin')
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect('/api/v1/realtime/ws', headers={'origin': origin} if origin else {}):
            pass
    assert error.value.code == 1008


def test_ws_requires_cookie_and_denies_scan_only_sessions(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect('/api/v1/realtime/ws', headers=ORIGIN):
            pass
    assert client.post('/api/v1/auth/inbound-scanner-login', json={'username': 'admin', 'password': 'test-password'}).status_code == 200
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect('/api/v1/realtime/ws', headers=ORIGIN):
            pass


@pytest.mark.parametrize('role,topics', [('shipper', ['tasks']), ('supplier', ['catalog', 'inbound']),
    ('retailer', ['catalog', 'inventory', 'outbound', 'shippers'])])
def test_ws_topics_are_permission_scoped_and_no_business_payload_is_sent(client, role, topics):
    login(client, role)
    with client.websocket_connect('/api/v1/realtime/ws', headers=ORIGIN) as socket:
        assert socket.receive_json() == {'type': 'ready', 'topics': topics}
        socket.send_json({'type': 'assign', 'task_id': 'foreign', 'shipper_id': role})
        with pytest.raises(WebSocketDisconnect) as error:
            socket.receive_json()
        assert error.value.code == 1008


def test_ws_invalidates_after_committed_command_and_closes_revoked_session(client, monkeypatch):
    headers = login(client, 'shipper')
    monkeypatch.setattr(realtime, 'INTERVAL_SECONDS', 0.05)
    with client.websocket_connect('/api/v1/realtime/ws', headers=ORIGIN) as socket:
        assert socket.receive_json() == {'type': 'ready', 'topics': ['tasks']}
        response = client.post('/api/v1/pickup-tasks/assigned/respond', headers={**headers, 'Idempotency-Key': 'ws-respond'}, json={'version': 1, 'accepted': True})
        assert response.status_code == 200, response.text
        for _ in range(20):
            message = socket.receive_json()
            if message['type'] == 'change':
                break
        assert message == {'type': 'change', 'topics': ['tasks']}
        assert client.post('/api/v1/auth/logout', headers=headers).status_code in {200, 204}
        for _ in range(20):
            message = socket.receive_json()
            if message['type'] == 'session-ended':
                break
        assert message == {'type': 'session-ended'}
        with pytest.raises(WebSocketDisconnect):
            socket.receive_json()


def test_revision_query_count_is_bounded_and_never_loads_secret_columns(client):
    login(client, 'admin')
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    user = db.get(User, 'admin')
    queries = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        queries.append(statement)
    connection = db.connection()
    event.listen(connection, 'before_cursor_execute', capture)
    try:
        value = realtime.visible_revisions(db, user)
    finally:
        event.remove(connection, 'before_cursor_execute', capture)
        generator.close()
    assert len(queries) <= 55
    assert all('password_hash' not in query and 'password_ciphertext' not in query for query in queries)
    assert all(len(signature) == 64 for signature in value.values())


def test_rollback_does_not_change_revision(client):
    login(client, 'shipper')
    before = revisions(client)
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    db.get(PickupTask, 'assigned').version += 1
    db.flush()
    db.rollback()
    generator.close()
    assert revisions(client) == before


@pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='Isolation assertion requires independent PostgreSQL transactions')
def test_uncommitted_write_is_not_visible_to_other_sessions(client):
    login(client, 'shipper')
    before = revisions(client)
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    db.get(PickupTask, 'assigned').version += 1
    db.flush()
    assert revisions(client) == before
    db.commit()
    assert revisions(client)['tasks'] != before['tasks']
    generator.close()
