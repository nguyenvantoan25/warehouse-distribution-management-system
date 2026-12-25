import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_racks import database
from tests.test_workflow import post
from app.modules.catalog.models import Organization, Sku, SupplyRelationship
from app.modules.inventory.models import Warehouse, InventoryBalance


def register(client, headers, code="DIST-01", name="Tên do admin nhập"):
    return post(
        client,
        headers,
        "/supply-relationships/by-code",
        {
            "supplier_id": "supplier-a",
            "sku_code": code,
            "product_name": name,
            "storage_grade": 5,
        },
        201,
    )


def test_supplier_entry_creates_catalog_and_is_atomic_and_scoped(client, monkeypatch):
    headers = login(client, "admin")
    relation = register(client, headers)
    same = register(client, headers)
    assert same == relation
    with database() as db:
        db.add(
            Organization(
                id="second-supplier", name="Nhà cung cấp thứ hai", kind="SUPPLIER"
            )
        )
        db.commit()
    second = post(
        client,
        headers,
        "/supply-relationships/by-code",
        {
            "supplier_id": "second-supplier",
            "sku_code": "DIST-01",
            "product_name": "Tên do admin nhập",
        },
        201,
    )
    assert second["sku_id"] == relation["sku_id"]
    assert second["owner_id"] == relation["owner_id"]
    assert second["id"] != relation["id"]
    with database() as db:
        wh = db.get(Warehouse, "WH")
        assert relation["owner_id"] == wh.owner_id
        assert db.get(Organization, wh.owner_id).kind == "WAREHOUSE"
        sku = db.get(Sku, relation["sku_id"])
        assert (sku.code, sku.name, sku.base_unit) == (
            "DIST-01",
            "Tên do admin nhập",
            "Thùng",
        )
        assert db.get(Sku, "sku-a").owner_id == "retailer-a"
        assert db.get(InventoryBalance, "balance-a").owner_id == "retailer-a"
    post(
        client,
        headers,
        "/supply-relationships/by-code",
        {
            "supplier_id": "supplier-a",
            "sku_code": "DIST-01",
            "product_name": "Tên khác",
        },
        409,
    )
    post(
        client,
        headers,
        "/supply-relationships/by-code",
        {
            "supplier_id": "supplier-a",
            "sku_code": "SKU",
            "product_name": "Không chuyển chủ hàng cũ",
        },
        409,
    )
    for user in ["retailer", "retailer-b", "supplier"]:
        login(client, user)
        assert relation["sku_id"] in [
            r["id"] for r in client.get("/api/v1/skus").json()
        ]
    with database() as db:
        from app.modules.auth.models import User

        monkeypatch.setenv("CENTRAL_WAREHOUSE_ID", "WH-B")
        db.commit()
    login(client, "supplier")
    assert relation["sku_id"] not in [
        r["id"] for r in client.get("/api/v1/skus").json()
    ]
    assert relation["id"] not in [
        r["id"] for r in client.get("/api/v1/supply-relationships").json()
    ]


def test_supplier_inbound_and_multiple_dealers_compete_for_warehouse_stock(client):
    from app.modules.catalog.models import StorageLocation

    with database() as db:
        slot = db.get(StorageLocation, "location-a")
        slot.rack_row = slot.rack_level = slot.rack_bay = slot.rack_depth = 1
        db.commit()
    headers = login(client, "admin")
    post(client, headers, '/inventory/rack-map/initialize', {'warehouse_id': 'WH', 'total_positions': 10000})
    relation = register(client, headers)
    supplier = login(client, "supplier")
    incoming = {
        "supplier_id": "supplier-a",
        "warehouse_id": "WH",
        "lines": [{"sku_id": relation["sku_id"], "quantity": 10}],
    }
    post(
        client,
        supplier,
        "/inbound-requests",
        {**incoming, "owner_id": "retailer-a"},
        422,
    )
    inbound = post(client, supplier, "/inbound-requests", incoming, 201)
    assert inbound["ownerId"] == relation["owner_id"]
    assert client.get("/api/v1/inventory/availability").status_code == 403
    headers = login(client, "admin")
    for action, details in [
        ("review", {"accepted": True}),
        (
            "receive",
            {
                "lines": [
                    {"line_id": inbound["lines"][0]["id"], "good": 10, "quarantined": 0}
                ]
            },
        ),
        ("putaway", {}),
    ]:
        if action == "receive":
            records = client.get(f'/api/v1/inbound-requests/{inbound["id"]}/cartons').json()['items']
            for record in records:
                inbound = post(client, headers, f'/inbound-requests/{inbound["id"]}/scan-carton', {'version': inbound['version'], 'code': record['code']})
        inbound = post(
            client,
            headers,
            f'/inbound-requests/{inbound["id"]}/{action}',
            {"version": inbound["version"], **details},
        )
    orders = []
    for user, dealer in [("retailer", "retailer-a"), ("retailer-b", "retailer-b")]:
        dealer_headers = login(client, user)
        availability = next(
            p
            for p in client.get("/api/v1/inventory/availability").json()
            if p["code"] == "DIST-01"
        )
        assert availability["available"] == 10
        assert set(availability) == {"id", "code", "name", "unit", "available"}
        order = post(
            client,
            dealer_headers,
            "/outbound-requests",
            {
                "owner_id": dealer,
                "warehouse_id": "WH",
                "lines": [{"sku_id": relation["sku_id"], "quantity": 6}],
            },
            201,
        )
        orders.append(order)
    # A dealer never gets the other dealer's document.
    assert [o["id"] for o in client.get("/api/v1/outbound-requests").json()] == [
        orders[1]["id"]
    ]
    headers = login(client, "admin")
    first = post(
        client,
        headers,
        f'/outbound-requests/{orders[0]["id"]}/approve',
        {"version": orders[0]["version"]},
    )
    post(
        client,
        headers,
        f'/outbound-requests/{orders[1]["id"]}/approve',
        {"version": orders[1]["version"]},
        409,
    )
    post(
        client,
        headers,
        f'/outbound-requests/{first["id"]}/cancel',
        {"version": first["version"]},
    )
    post(
        client,
        headers,
        f'/outbound-requests/{orders[1]["id"]}/approve',
        {"version": orders[1]["version"]},
    )
    with database() as db:
        balances = db.scalars(
            select(InventoryBalance).where(InventoryBalance.sku_code == "DIST-01")
        ).all()
        assert len(balances) == 10 and all(b.owner_id == relation['owner_id'] and b.on_hand == 1 for b in balances)
        assert sum(b.reserved for b in balances) == 6


def test_no_implicit_warehouse_or_product_on_failed_registration(client):
    headers = login(client, "admin")
    post(
        client,
        headers,
        "/supply-relationships/by-code",
        {"supplier_id": "supplier-a", "sku_code": "NEW", "product_name": " "},
        422,
    )
    with database() as db:
        assert db.get(Warehouse, "WH").owner_id is None
        assert (
            db.scalar(select(func.count()).select_from(Sku).where(Sku.code == "NEW"))
            == 0
        )


def test_admin_cannot_create_inbound_even_for_an_authorized_supplier_sku(client):
    headers = login(client, "admin")
    relation = register(client, headers)
    post(
        client,
        headers,
        "/inbound-requests",
        {
            "supplier_id": "supplier-a",
            "warehouse_id": "WH",
            "lines": [{"sku_id": relation["sku_id"], "quantity": 1}],
        },
        403,
    )


def test_warehouse_owner_migration_preserves_existing_stock(client, monkeypatch):
    import importlib
    from alembic.operations import Operations
    from alembic.migration import MigrationContext

    migration = importlib.import_module(
        "migrations.versions.20261128_05_warehouse_owner"
    )
    with database() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("DDL preservation is checked on PostgreSQL")
        ops = Operations(MigrationContext.configure(db.connection()))
        ops.drop_column("warehouses", "owner_id")
        monkeypatch.setattr(migration, "op", ops)
        migration.upgrade()
        db.expire_all()
        assert db.get(Warehouse, "WH").owner_id is None
        assert db.get(InventoryBalance, "balance-a").owner_id == "retailer-a"
        assert db.get(InventoryBalance, "balance-a").on_hand == 10
        db.commit()
