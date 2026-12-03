from sqlalchemy import select, func
from tests.test_access import client
from app.main import app
from app.core.database import get_db
from app.modules.auth.models import AccessSession
from tests.test_access import login
from tests.test_workflow import post
from app.modules.inventory.models import InventoryBalance, InventoryPosting
from app.modules.handover.models import Receipt


def test_android_login_rejects_admin_without_creating_session(client):
    response = client.post(
        "/api/v1/auth/shipper-login",
        json={"username": "admin", "password": "test-password"},
    )
    assert response.status_code == 403
    generator = app.dependency_overrides[get_db]()
    with next(generator) as db:
        assert db.scalar(select(func.count()).select_from(AccessSession)) == 0
    generator.close()


def test_android_shipper_login_cookie_csrf_and_own_scope(client):
    response = client.post(
        "/api/v1/auth/shipper-login",
        json={"username": "shipper", "password": "test-password"},
    )
    assert response.status_code == 200
    profile = response.json()
    assert profile["role"] == "SHIPPER"
    tasks = client.get("/api/v1/pickup-tasks").json()
    assert [t["id"] for t in tasks] == ["assigned"]
    assert client.get("/api/v1/pickup-tasks/foreign").status_code == 404
    assert (
        client.post(
            "/api/v1/pickup-tasks/assigned/respond",
            json={"version": 1, "accepted": True},
        ).status_code
        == 403
    )


def test_android_login_does_not_accept_wrong_password(client):
    response = client.post(
        "/api/v1/auth/shipper-login", json={"username": "shipper", "password": "wrong"}
    )
    assert response.status_code == 401


def test_android_handover_scan_retry_and_scoped_receipt(client):
    profile = client.post(
        "/api/v1/auth/shipper-login",
        json={"username": "shipper", "password": "test-password"},
    ).json()
    headers = {"X-CSRF-Token": profile["csrfToken"]}
    task = client.get("/api/v1/pickup-tasks/assigned").json()
    assert client.get("/api/v1/pickup-tasks/assigned/receipt").status_code == 409
    for action, extra in [("respond", {"accepted": True}), ("arrive", {})]:
        task = post(client, headers, f'/pickup-tasks/assigned/{action}', {"version": task["version"], **extra})
    post(client, headers, "/pickup-tasks/assigned/scan", {"version": task["version"], "package_code": "WRONG"}, 422)
    assert client.get("/api/v1/pickup-tasks/assigned").json()["scannedCodes"] == []
    task = post(client, headers, "/pickup-tasks/assigned/scan", {"version": task["version"], "package_code": "P1"})
    post(client, headers, "/pickup-tasks/assigned/scan", {"version": task["version"], "package_code": "P1"}, 409)
    assert client.get("/api/v1/pickup-tasks/assigned").json()["scannedCodes"] == ["P1"]
    body = {"version": task["version"]}
    result = post(client, headers, "/pickup-tasks/assigned/shipper-confirm", body, key="mobile-confirm")
    # The Android retry reads before replaying the exact command/key after a lost response.
    assert client.get("/api/v1/pickup-tasks/assigned").json()["status"] == "pending_confirmations"
    assert post(client, headers, "/pickup-tasks/assigned/shipper-confirm", body, key="mobile-confirm") == result
    generator = app.dependency_overrides[get_db]()
    with next(generator) as db:
        assert db.get(InventoryBalance, "balance-a").on_hand == 10
        assert db.scalar(select(func.count()).select_from(Receipt)) == 0
    generator.close()
    admin = login(client, "admin")
    post(client, admin, "/pickup-tasks/assigned/warehouse-confirm", {"version": result["version"]}, key="mobile-warehouse")
    profile = client.post("/api/v1/auth/shipper-login", json={"username": "shipper", "password": "test-password"}).json()
    receipt = client.get("/api/v1/pickup-tasks/assigned/receipt").json()
    assert receipt["number"] == "BBBG-T1"
    assert {row["side"] for row in receipt["confirmations"]} == {"shipper", "warehouse"}
    assert receipt["stockIssues"][0]["quantity"] == 3
    assert client.get("/api/v1/pickup-tasks/foreign/receipt").status_code == 404
    assert post(client, {"X-CSRF-Token": profile["csrfToken"]}, "/pickup-tasks/assigned/shipper-confirm", body, key="mobile-confirm") == result
    generator = app.dependency_overrides[get_db]()
    with next(generator) as db:
        assert db.get(InventoryBalance, "balance-a").on_hand == 7
        assert db.scalar(select(func.count()).select_from(Receipt)) == 1
        assert db.scalar(select(func.count()).select_from(InventoryPosting)) == 1
    generator.close()
