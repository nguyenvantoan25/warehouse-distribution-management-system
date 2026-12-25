import base64
import struct
import zlib
import pytest
from sqlalchemy import select

from tests.test_access import client, login
from app.core.database import get_db
from app.core.commands import AuditLog, CommandReceipt
from app.modules.auth.avatar import UserAvatar


def pixels(value=80):
    return base64.b64encode(bytes([value, 90, 170, 255]) * (256 * 256)).decode()


@pytest.mark.parametrize("role", ["admin", "supplier", "retailer", "shipper"])
def test_private_avatar_persists_replays_and_removes_without_credentials_change(client, role):
    headers = login(client, role)
    before = client.get('/api/v1/auth/me').json()
    assert before['avatarUrl'] is None
    result = client.post('/api/v1/auth/avatar', headers=headers, json={'pixels': pixels()})
    assert result.status_code == 200
    url = result.json()['avatarUrl']
    assert url.startswith('/api/v1/auth/avatar?v=')
    assert client.post('/api/v1/auth/avatar', headers=headers, json={'pixels': pixels()}).json() == result.json()
    image = client.get(url)
    assert image.status_code == 200 and image.headers['content-type'] == 'image/png'
    assert image.headers['x-content-type-options'] == 'nosniff'
    assert 'no-store' in image.headers['cache-control']
    assert image.content[:8] == b'\x89PNG\r\n\x1a\n'
    assert struct.unpack('!2I', image.content[16:24]) == (256, 256)
    # Validate every generated PNG chunk's CRC and the actual decoded pixels.
    offset, compressed = 8, b''
    while offset < len(image.content):
        size = struct.unpack('!I', image.content[offset:offset+4])[0]
        kind = image.content[offset+4:offset+8]
        data = image.content[offset+8:offset+8+size]
        assert zlib.crc32(kind+data) & 0xffffffff == struct.unpack('!I', image.content[offset+8+size:offset+12+size])[0]
        if kind == b'IDAT': compressed += data
        offset += size+12
    assert zlib.decompress(compressed) == (b'\x00'+bytes([80,90,170,255])*256)*256
    headers = login(client, role)
    assert client.get('/api/v1/auth/me').json()['avatarUrl'] == url
    assert client.post('/api/v1/auth/avatar', headers={**headers,'Idempotency-Key':'conflict'}, json={'pixels':pixels(50)}).status_code == 200
    assert client.post('/api/v1/auth/avatar', headers={**headers,'Idempotency-Key':'conflict'}, json={'pixels':pixels(60)}).status_code == 409
    result = client.post('/api/v1/auth/avatar', headers={**headers,'Idempotency-Key':'remove'}, json={'pixels':None})
    assert result.status_code == 200 and result.json()['avatarUrl'] is None
    assert client.get('/api/v1/auth/avatar').status_code == 404
    assert client.get('/api/v1/auth/me').json()['role'] == before['role']


def test_avatar_auth_csrf_scope_and_no_blob_in_audit(client):
    assert client.get('/api/v1/auth/avatar').status_code == 401
    assert client.post('/api/v1/auth/avatar', json={'pixels':pixels()}).status_code == 401
    headers = login(client, 'admin')
    assert client.post('/api/v1/auth/avatar', json={'pixels':pixels()}).status_code == 403
    assert client.post('/api/v1/auth/avatar', headers=headers, json={'pixels':pixels(),'user_id':'supplier'}).status_code == 422
    assert client.post('/api/v1/auth/avatar', headers=headers, json={'pixels':pixels()}).status_code == 200
    login(client,'supplier')
    assert client.get('/api/v1/auth/avatar?v=admin').status_code == 404
    db = next(app_db := get_test_db())
    try:
        assert db.get(UserAvatar,'admin') is not None
        for row in db.scalars(select(AuditLog).where(AuditLog.action=='profile.avatar')):
            assert len(str(row.after)) < 300 and 'pixels' not in str(row.after)
        for row in db.scalars(select(CommandReceipt)):
            assert len(str(row.response)) < 300
    finally:
        app_db.close()


def get_test_db():
    from app.main import app
    yield from app.dependency_overrides[get_db]()


@pytest.mark.parametrize('payload', [{'pixels':'<svg/>'}, {'pixels':'A'*349528}, {'pixels':'A'*349529}, {}, {'pixels':42}, {'pixels':'data:image/png;base64,AAAA'}])
def test_bad_avatar_is_rejected_without_writes(client,payload):
    headers=login(client,'admin')
    assert client.post('/api/v1/auth/avatar',headers=headers,json=payload).status_code == 422
    assert client.get('/api/v1/auth/me').json()['avatarUrl'] is None


def test_scanner_session_cannot_read_or_change_avatar(client):
    response=client.post('/api/v1/auth/inbound-scanner-login',json={'username':'admin','password':'test-password'})
    assert response.status_code == 200
    headers={'X-CSRF-Token':response.json()['csrfToken'],'Idempotency-Key':'scanner-avatar'}
    assert client.get('/api/v1/auth/avatar').status_code == 403
    assert client.post('/api/v1/auth/avatar',headers=headers,json={'pixels':pixels()}).status_code == 403
