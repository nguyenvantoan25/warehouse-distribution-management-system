import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_racks import database
from tests.test_workflow import post
from app.modules.catalog.models import Sku, SupplyRelationship, Organization


def test_code_relation_derives_owner_and_controls_inbound(client):
    admin = login(client, "admin")
    with database() as db:
        db.add(
            Sku(
                id="new-supply",
                code="MANUAL-01",
                name="Actual input",
                base_unit="Thùng",
                owner_id="retailer-a",
            )
        )
        db.commit()
    body = {
        "supplier_id": "supplier-a",
        "owner_id": "retailer-a",
        "warehouse_id": "WH",
        "lines": [{"sku_id": "new-supply", "quantity": 2}],
    }
    # Admin cannot bypass the same supplier whitelist either.
    post(client, admin, "/inbound-requests", body, 403)
    supplier = login(client, "supplier")
    post(client, supplier, "/inbound-requests", body, 403)
    admin = login(client, "admin")
    payload = {"supplier_id": "supplier-a", "sku_code": " MANUAL-01 "}
    created = post(
        client, admin, "/supply-relationships/by-code", payload, 201, "manual-code"
    )
    assert created["owner_id"] == "retailer-a" and created["sku_id"] == "new-supply"
    assert (
        post(
            client, admin, "/supply-relationships/by-code", payload, 201, "manual-code"
        )
        == created
    )
    assert (
        post(client, admin, "/supply-relationships/by-code", payload, 201)["id"]
        == created["id"]
    )
    with database() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(SupplyRelationship)
                .where(SupplyRelationship.sku_id == "new-supply")
            )
            == 1
        )
    supplier = login(client, "supplier")
    result = post(client, supplier, "/inbound-requests", body, 201)
    assert result["supplierId"] == "supplier-a"
    body["lines"] = [{"sku_id": "sku-b", "quantity": 1}]
    post(client, supplier, "/inbound-requests", body, 422)


@pytest.mark.parametrize("role", ["supplier", "retailer", "shipper", "dispatch"])
def test_only_admin_can_grant_supply_by_code(client, role):
    post(
        client,
        login(client, role),
        "/supply-relationships/by-code",
        {"supplier_id": "supplier-a", "sku_code": "SKU"},
        403,
    )


def test_invalid_and_inactive_code_relations_are_rejected(client):
    headers = login(client, "admin")
    path = "/supply-relationships/by-code"
    post(
        client, headers, path, {"supplier_id": "supplier-a", "sku_code": "UNKNOWN"}, 422
    )
    post(client, headers, path, {"supplier_id": "retailer-a", "sku_code": "SKU"}, 422)
    post(client, headers, path, {"supplier_id": "supplier-a", "sku_code": " "}, 422)
    post(
        client,
        headers,
        path,
        {"supplier_id": "supplier-a", "sku_code": "SKU", "owner_id": "retailer-b"},
        422,
    )
    with database() as db:
        db.get(Organization, "supplier-a").active = False
        db.commit()
    post(client, headers, path, {"supplier_id": "supplier-a", "sku_code": "SKU-B"}, 422)


def test_supply_code_requires_csrf_and_idempotency_key(client):
    headers = login(client, "admin")
    body = {"supplier_id": "supplier-a", "sku_code": "SKU"}
    assert (
        client.post("/api/v1/supply-relationships/by-code", json=body).status_code
        == 403
    )
    no_key = {key: value for key, value in headers.items() if key != "Idempotency-Key"}
    assert (
        client.post(
            "/api/v1/supply-relationships/by-code", headers=no_key, json=body
        ).status_code
        == 400
    )
