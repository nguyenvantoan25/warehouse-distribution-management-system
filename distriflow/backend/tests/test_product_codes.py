import re

import pytest
from sqlalchemy import func, select

from app.modules.catalog.models import Organization, Sku, StorageLocation
from tests.test_access import client, login
from tests.test_racks import database
from tests.test_workflow import post


PATH = "/supply-relationships/by-code"


def test_automatic_code_is_stable_shared_and_used_by_inbound(client):
    admin = login(client, "admin")
    body = {"supplier_id": "supplier-a", "product_name": "Mặt hàng mới", "storage_grade": 5}
    result = post(client, admin, PATH, body, 201, "auto-product")
    assert re.fullmatch(r"SP-[0-9A-F]{12}", result["sku_code"])
    assert post(client, admin, PATH, body, 201, "auto-product") == result
    post(client, admin, PATH, {**body, "product_name": "  MẶT HÀNG   MỚI  "}, 409)
    with database() as db:
        product = db.get(Sku, result["sku_id"])
        assert product.code == result["sku_code"]
        assert product.base_unit == "Thùng"
        assert db.scalar(select(func.count()).select_from(Sku).where(Sku.code == product.code)) == 1
        db.add(Organization(id="supplier-extra", name="NCC khác", kind="SUPPLIER"))
        db.commit()
    linked = post(client, admin, PATH, {"supplier_id": "supplier-extra", "sku_code": result["sku_code"]}, 201)
    assert linked["sku_id"] == result["sku_id"]
    assert linked["sku_code"] == result["sku_code"]
    supplier = login(client, "supplier")
    assert any(row["code"] == result["sku_code"] for row in client.get("/api/v1/skus").json())
    inbound = post(client, supplier, "/inbound-requests", {
        "supplier_id": "supplier-a", "owner_id": result["owner_id"], "warehouse_id": "WH",
        "lines": [{"sku_id": result["sku_id"], "quantity": 2}],
    }, 201)
    assert inbound["lines"][0]["skuId"] == result["sku_id"]
    assert inbound["lines"][0]["skuCode"] == result["sku_code"]
    admin = login(client, "admin")
    with database() as db:
        slot = db.get(StorageLocation, "location-a")
        slot.rack_row = slot.rack_level = slot.rack_bay = slot.rack_depth = 1
        db.commit()
    post(client, admin, '/inventory/rack-map/initialize', {'warehouse_id': 'WH', 'total_positions': 10000})
    for action, details in [
        ("review", {"accepted": True}),
        ("receive", {"lines": [{"line_id": inbound["lines"][0]["id"], "good": 2, "quarantined": 0}]}),
        ("putaway", {}),
    ]:
        if action == "receive":
            records = client.get(f'/api/v1/inbound-requests/{inbound["id"]}/cartons').json()['items']
            for record in records:
                inbound = post(client, admin, f'/inbound-requests/{inbound["id"]}/scan-carton', {'version': inbound['version'], 'code': record['code']})
        inbound = post(client, admin, f'/inbound-requests/{inbound["id"]}/{action}',
                       {"version": inbound["version"], **details})
    retailer = login(client, "retailer")
    available = next(row for row in client.get("/api/v1/inventory/availability").json() if row["id"] == result["sku_id"])
    assert available["code"] == result["sku_code"]
    assert available["available"] == 2
    outbound = post(client, retailer, "/outbound-requests", {
        "owner_id": "retailer-a", "warehouse_id": "WH",
        "lines": [{"sku_id": result["sku_id"], "quantity": 1}],
    }, 201)
    assert outbound["lines"][0]["skuCode"] == result["sku_code"]


def test_different_new_products_have_different_codes_without_rewriting_legacy(client):
    admin = login(client, "admin")
    results = [post(client, admin, PATH, {"supplier_id": "supplier-a", "product_name": name, "storage_grade": 3}, 201)
               for name in ["Hàng A", "Hàng B"]]
    assert results[0]["sku_code"] != results[1]["sku_code"]
    with database() as db:
        assert db.get(Sku, "sku-a").code == "SKU"


@pytest.mark.parametrize("body", [
    {"supplier_id": "supplier-a"},
    {"supplier_id": "supplier-a", "product_name": "Mới"},
    {"supplier_id": "supplier-a", "product_name": "Mới", "storage_grade": 6},
    {"supplier_id": "supplier-a", "product_name": "Mới", "storage_grade": 5, "sku_code": " "},
])
def test_automatic_product_requires_valid_name_and_grade(client, body):
    post(client, login(client, "admin"), PATH, body, 422)


@pytest.mark.parametrize("role", ["supplier", "retailer", "shipper"])
def test_only_admin_can_generate_product_code(client, role):
    post(client, login(client, role), PATH,
         {"supplier_id": "supplier-a", "product_name": "Không được cấp", "storage_grade": 5}, 403)
