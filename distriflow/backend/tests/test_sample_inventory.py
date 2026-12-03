import pytest
from fastapi import HTTPException
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_racks import database, initialize
from app.setup.sample_inventory import install_samples, SAMPLE_PRODUCTS
from app.modules.auth.models import User
from app.modules.catalog.models import Sku, StorageLocation
from app.modules.inventory.models import InventoryBalance, InboundPosting
from app.modules.inbound.models import InboundRequest
from app.modules.catalog.storage_policy import storage_policy


def test_explicit_sample_batch_is_complete_scoped_and_idempotent(client):
    initialize(client)
    with database() as db:
        original_hash = db.get(User, "retailer").password_hash
        db.get(User, "retailer").warehouse_scope = ""
        db.commit()
        result = install_samples(db, "admin", "retailer", "WH")
        assert result["sample"] is True
        assert result["products"] == 6
        assert result["totalCartons"] == 4950
        assert result["receipt"]["status"] == "stocked"
        assert db.get(User, "retailer").password_hash == original_hash
        assert db.get(User, "retailer").warehouse_scope == "Kho A"
        assert install_samples(db, "admin", "retailer", "WH") == result
        assert db.scalar(select(func.count()).select_from(InboundRequest)) == 1
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 9
        assert db.get(InventoryBalance, "balance-a").on_hand == 10
        for line in result["receipt"]["lines"]:
            sku = db.get(Sku, line["skuId"])
            policy = storage_policy(sku.storage_grade)
            assert sku.base_unit == "Thùng"
            assert sum(p["quantity"] for p in line["locations"]) == line["quantity"]
            for p in line["locations"]:
                loc = db.scalar(
                    select(StorageLocation).where(
                        StorageLocation.warehouse_id == "WH",
                        StorageLocation.code == p["code"],
                    )
                )
                assert loc.rack_level in policy["levels"]
                assert p["quantity"] <= policy["capacity"]
    login(client, "retailer")
    available = client.get("/api/v1/inventory/availability")
    assert available.status_code == 200
    quantities = {p["code"]: p["available"] for p in available.json()}
    assert all(quantities[p["code"]] == p["quantity"] for p in SAMPLE_PRODUCTS)


def test_sample_batch_rolls_back_profile_catalog_and_stock_when_slots_missing(client):
    with database() as db:
        db.get(User, "retailer").warehouse_scope = ""
        db.commit()
        with pytest.raises(HTTPException) as error:
            install_samples(db, "admin", "retailer", "WH")
        assert error.value.status_code == 409
        db.rollback()
        assert db.get(User, "retailer").warehouse_scope == ""
        assert not db.scalar(select(Sku).where(Sku.code.like("MAU-%")))
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 0


def test_sample_batch_never_reassigns_an_existing_different_warehouse(client):
    with database() as db:
        db.get(User, "retailer").warehouse_scope = "Kho B"
        db.commit()
        with pytest.raises(ValueError, match="Không tự đổi"):
            install_samples(db, "admin", "retailer", "WH")
        db.rollback()
        assert not db.scalar(select(Sku).where(Sku.code.like("MAU-%")))
