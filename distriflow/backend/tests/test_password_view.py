import json
import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select
from tests.test_access import client, login
from tests.test_directory import body, post, PASSWORD, PATH
from tests.test_racks import database
from app.core.commands import AuditLog, CommandReceipt
from app.modules.auth.models import User
from app.modules.auth.access import password_hash
from app.setup.import_viewable_passwords import import_verified


@pytest.fixture(autouse=True)
def encryption_key(monkeypatch):
    monkeypatch.setenv('ACCOUNT_PASSWORD_KEY', Fernet.generate_key().decode())


def create(client):
    headers = login(client, 'admin')
    account = post(client, headers, PATH, body('SHIPPER'), 201).json()
    return headers, account


def reveal(client, headers, account, password='test-password', code=200):
    return post(client, headers, PATH + '/' + account['id'] + '/password/reveal', {
        'version': account['version'], 'admin_password': password,
    }, code)


def test_reveal_requires_reauth_and_never_caches_or_audits_plaintext(client):
    headers, account = create(client)
    assert account['passwordViewAvailable'] is True
    with database() as db:
        user = db.get(User, account['id'])
        assert user.password_ciphertext and PASSWORD not in user.password_ciphertext
        assert user.password_hash != PASSWORD
        receipts = len(db.scalars(select(CommandReceipt)).all())
    response = reveal(client, headers, account)
    assert response.json() == {'password': PASSWORD}
    assert 'no-store' in response.headers['cache-control']
    assert PASSWORD not in client.get(PATH).text
    assert PASSWORD not in client.get('/api/v1/auth/me').text
    assert PASSWORD not in client.get('/api/v1/realtime/revision').text
    with database() as db:
        logs = db.scalars(select(AuditLog)).all()
        assert any(log.action == 'directory.password.view' for log in logs)
        assert PASSWORD not in json.dumps([(log.before, log.after) for log in logs])
        assert len(db.scalars(select(CommandReceipt)).all()) == receipts


def test_profile_edit_preserves_viewable_password_and_reset_updates_both_copies(client):
    headers, account = create(client)
    with database() as db:
        previous = (db.get(User, account['id']).password_hash, db.get(User, account['id']).password_ciphertext)
    values = {'version': account['version'], 'name': 'Updated Name', 'username': account['username']}
    account = post(client, headers, PATH + '/' + account['id'] + '/update', values).json()
    with database() as db:
        user = db.get(User, account['id'])
        assert previous == (user.password_hash, user.password_ciphertext)
    assert reveal(client, headers, account).json()['password'] == PASSWORD
    values.update(version=account['version'], password=PASSWORD + '-changed')
    account = post(client, headers, PATH + '/' + account['id'] + '/update', values).json()
    assert reveal(client, headers, account).json()['password'] == PASSWORD + '-changed'


@pytest.mark.parametrize('role', ['supplier', 'retailer', 'shipper'])
def test_non_admin_cannot_reveal_password(client, role):
    _, account = create(client)
    headers = login(client, role)
    reveal(client, headers, account, code=403)


def test_no_unauthenticated_csrf_foreign_deleted_or_stale_disclosure(client):
    headers, account = create(client)
    path = PATH + '/' + account['id'] + '/password/reveal'
    data = {'version': account['version'], 'admin_password': 'test-password'}
    assert client.post(path, json=data).status_code == 403
    reveal(client, headers, {**account, 'version': account['version'] + 1}, code=409)
    with database() as db:
        db.get(User, account['id']).role = 'WAREHOUSE_ADMIN'
        db.commit()
    reveal(client, headers, account, code=404)
    client.cookies.clear()
    assert client.post(path, json=data).status_code == 401


def test_admin_reauth_is_rate_limited_and_secrets_are_not_in_failed_audit(client):
    headers, account = create(client)
    for _ in range(5): reveal(client, headers, account, 'incorrect-secret', 403)
    reveal(client, headers, account, code=429)
    with database() as db:
        logs = db.scalars(select(AuditLog).where(AuditLog.action == 'directory.password.reauth_failed')).all()
        assert len(logs) == 5
        assert 'incorrect-secret' not in json.dumps([(log.before, log.after) for log in logs])


def test_legacy_missing_key_tampering_and_external_reset_fail_closed(client, monkeypatch):
    headers, account = create(client)
    reveal(client, headers, {'id': 'shipper', 'version': 1}, code=409)
    monkeypatch.delenv('ACCOUNT_PASSWORD_KEY')
    reveal(client, headers, account, code=503)
    monkeypatch.setenv('ACCOUNT_PASSWORD_KEY', Fernet.generate_key().decode())
    reveal(client, headers, account, code=409)


def test_changed_hash_never_reveals_outdated_password_and_delete_erases_ciphertext(client):
    headers, account = create(client)
    with database() as db:
        user = db.get(User, account['id'])
        user.password_hash = password_hash('external-reset-password')
        db.commit(); account['version'] = user.version
    reveal(client, headers, account, code=409)
    post(client, headers, PATH + '/' + account['id'] + '/delete', {'version': account['version']})
    with database() as db: assert db.get(User, account['id']).password_ciphertext is None
    reveal(client, headers, account, code=409)


def test_import_uses_only_verified_local_managed_credentials_and_preserves_hash(client):
    login(client, 'admin')
    rows = [{'username': 'shipper', 'password': 'test-password'},
            {'username': 'supplier', 'password': 'wrong-local-password'},
            {'username': 'admin', 'password': 'test-password'}]
    with database() as db:
        previous = db.get(User, 'shipper').password_hash
        assert import_verified(db, rows) == 1
        assert import_verified(db, rows) == 0
        assert db.get(User, 'shipper').password_hash == previous
        assert db.get(User, 'shipper').password_ciphertext
        assert db.get(User, 'supplier').password_ciphertext is None
        assert db.get(User, 'admin').password_ciphertext is None
