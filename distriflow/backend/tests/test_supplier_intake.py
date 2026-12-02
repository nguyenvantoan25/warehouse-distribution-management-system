from tests.test_access import client, login
from tests.test_racks import database
from tests.test_distribution import register
from tests.test_workflow import post
from app.modules.auth.models import User
from app.modules.catalog.models import Organization


def setup_supplier(client):
    relation = register(client, login(client, "admin"))
    with database() as db:
        db.get(User, "supplier").warehouse_scope = ""
        db.commit()
    return relation, login(client, "supplier")


def test_admin_config_fills_routing_without_supplier_scope_and_admin_receives(client):
    relation, headers = setup_supplier(client)
    context = client.get("/api/v1/inbound-requests/supplier-context").json()
    assert context == {
        "products": [
            {
                "id": relation["sku_id"],
                "code": "DIST-01",
                "name": "Tên do admin nhập",
                "unit": "Thùng",
            }
        ]
    }
    body = {"lines": [{"sku_id": relation["sku_id"], "quantity": 12}]}
    incoming = post(
        client, headers, "/inbound-requests/from-supplier", body, 201, "send-configured"
    )
    assert (
        post(
            client,
            headers,
            "/inbound-requests/from-supplier",
            body,
            201,
            "send-configured",
        )
        == incoming
    )
    assert incoming["warehouseId"] == "WH" and incoming["supplierId"] == "supplier-a"
    assert incoming["ownerId"] == relation["owner_id"]
    assert incoming["id"] in [
        r["id"] for r in client.get("/api/v1/inbound-requests").json()
    ]
    login(client, "admin")
    assert incoming["id"] in [
        r["id"] for r in client.get("/api/v1/inbound-requests").json()
    ]
    assert incoming["status"] == "submitted"


def test_supplier_cannot_forge_metadata_or_goods(client):
    relation, headers = setup_supplier(client)
    body = {"lines": [{"sku_id": relation["sku_id"], "quantity": 1}]}
    for key in ["warehouse_id", "supplier_id", "owner_id"]:
        post(
            client,
            headers,
            "/inbound-requests/from-supplier",
            {**body, key: "forged"},
            422,
        )
    post(
        client,
        headers,
        "/inbound-requests/from-supplier",
        {"lines": [{"sku_id": "sku-a", "quantity": 1}]},
        403,
    )
    post(
        client,
        headers,
        "/inbound-requests/from-supplier",
        {"lines": body["lines"] * 2},
        422,
    )
    post(
        client,
        headers,
        "/inbound-requests/from-supplier",
        {"lines": [{"sku_id": relation["sku_id"], "quantity": 0}]},
        422,
    )
    admin = login(client, "admin")
    assert client.get("/api/v1/inbound-requests/supplier-context").status_code == 403
    post(client, admin, "/inbound-requests/from-supplier", body, 403)


def test_multiple_receiving_warehouses_are_not_guessed(client):
    relation, _ = setup_supplier(client)
    with database() as db:
        db.get(User, "admin").warehouse_scope = "Kho B"
        db.commit()
    second = register(client, login(client, "admin"), "DIST-02", "Hàng kho B")
    headers = login(client, "supplier")
    assert client.get("/api/v1/inbound-requests/supplier-context").status_code == 422
    post(
        client,
        headers,
        "/inbound-requests/from-supplier",
        {"lines": [{"sku_id": relation["sku_id"], "quantity": 1}]},
        422,
    )
    with database() as db:
        db.get(User, "supplier").warehouse_scope = "Kho A"
        db.commit()
    headers = login(client, "supplier")
    assert [
        p["id"]
        for p in client.get("/api/v1/inbound-requests/supplier-context").json()[
            "products"
        ]
    ] == [relation["sku_id"]]
    post(
        client,
        headers,
        "/inbound-requests/from-supplier",
        {"lines": [{"sku_id": second["sku_id"], "quantity": 1}]},
        403,
    )


def test_missing_or_inactive_configuration_is_clear_and_cannot_submit(client):
    headers = login(client, "supplier")
    assert client.get("/api/v1/inbound-requests/supplier-context").status_code == 422
    post(
        client,
        headers,
        "/inbound-requests/from-supplier",
        {"lines": [{"sku_id": "sku-a", "quantity": 1}]},
        422,
    )
    _, headers = setup_supplier(client)
    with database() as db:
        db.get(Organization, "supplier-a").active = False
        db.commit()
    assert client.get("/api/v1/inbound-requests/supplier-context").status_code == 422
