import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_racks import database
from tests.test_workflow import post
from app.modules.catalog.models import Sku, StorageLocation
from app.modules.inbound.models import InboundRequest, InboundLine
from app.modules.inventory.models import (
    InventoryBalance,
    BalanceLocation,
    InboundPosting,
)


def received(db, request_id="incoming", items=None):
    items = items or [("sku-a", 3, 0)]
    for sku_id, _, _ in items:
        db.get(Sku, sku_id).storage_grade = 5
    slot = db.get(StorageLocation, "location-a")
    slot.rack_row = slot.rack_level = slot.rack_bay = slot.rack_depth = 1
    db.add(
        InboundRequest(
            id=request_id,
            code=request_id,
            warehouse_id="WH",
            owner_id="retailer-a",
            supplier_id="supplier-a",
            status="received",
            # These fixtures model receipts already checked in before carton tracking.
            carton_tracking=False,
            version=1,
        )
    )
    db.flush()
    for index, (sku_id, good, quarantined) in enumerate(items):
        db.add(
            InboundLine(
                id=f"{request_id}-{index}",
                request_id=request_id,
                sku_id=sku_id,
                quantity=max(good + quarantined, 1),
                good=good,
                quarantined=quarantined,
            )
        )
    db.commit()


def test_auto_allocates_distinct_empty_positions_and_replays_without_double_stock(
    client,
):
    with database() as db:
        db.add(
            Sku(
                id="sku-c",
                code="SKU-C",
                name="Other SKU",
                base_unit="Thùng",
                owner_id="retailer-a",
            )
        )
        db.add_all(
            [
                StorageLocation(
                    id="low",
                    code="H01-T01-C02",
                    warehouse_id="WH",
                    rack_row=1,
                    rack_level=1,
                    rack_bay=2,
                    rack_depth=1,
                ),
                StorageLocation(
                    id="high",
                    code="H01-T02-C01",
                    warehouse_id="WH",
                    rack_row=1,
                    rack_level=2,
                    rack_bay=1,
                    rack_depth=1,
                ),
                StorageLocation(
                    id="outside",
                    code="H01-T01-C01",
                    warehouse_id="WH-B",
                    rack_row=1,
                    rack_level=1,
                    rack_bay=1,
                    rack_depth=1,
                ),
                BalanceLocation(balance_id="balance-a", location_id="location-a"),
            ]
        )
        db.flush()
        received(db, items=[("sku-a", 3, 0), ("sku-c", 2, 1)])
    headers = login(client, "admin")
    result = post(
        client,
        headers,
        "/inbound-requests/incoming/putaway",
        {"version": 1},
        key="auto-putaway",
    )
    assert result["status"] == "stocked"
    assert [
        line["locationCode"]
        for line in sorted(result["lines"], key=lambda line: line["skuId"])
    ] == ["H01-T01-C02", "H01-T02-C01"]
    assert (
        post(
            client,
            headers,
            "/inbound-requests/incoming/putaway",
            {"version": 1},
            key="auto-putaway",
        )
        == result
    )
    post(client, headers, "/inbound-requests/incoming/putaway", {"version": 1}, 409)
    with database() as db:
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 2
        assert db.scalar(select(func.sum(InboundPosting.quantity))) == 6
        assert db.scalar(select(func.sum(InventoryBalance.on_hand))) == 16
        assert db.scalar(select(func.sum(InventoryBalance.unavailable))) == 1
        assert db.get(InventoryBalance, "balance-a").on_hand == 10


def test_full_warehouse_rolls_back_entire_document_not_partial_stock(client):
    with database() as db:
        db.add(
            Sku(
                id="sku-c",
                code="SKU-C",
                name="Other SKU",
                base_unit="Thùng",
                owner_id="retailer-a",
            )
        )
        db.add(StorageLocation(id="outside", code="Outside", warehouse_id="WH-B"))
        db.flush()
        received(db, items=[("sku-a", 3, 0), ("sku-c", 2, 0)])
    post(
        client,
        login(client, "admin"),
        "/inbound-requests/incoming/putaway",
        {"version": 1},
        409,
    )
    with database() as db:
        assert db.get(InboundRequest, "incoming").status == "received"
        assert db.get(InboundRequest, "incoming").version == 1
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 0
        assert db.scalar(select(func.sum(InventoryBalance.on_hand))) == 10


def test_empty_recorded_position_can_be_reused_without_deleting_history(client):
    with database() as db:
        balance = db.get(InventoryBalance, "balance-a")
        balance.on_hand = 0
        balance.reserved = 0
        db.add(BalanceLocation(balance_id=balance.id, location_id="location-a"))
        received(db)
    result = post(
        client,
        login(client, "admin"),
        "/inbound-requests/incoming/putaway",
        {"version": 1},
    )
    assert result["lines"][0]["locationCode"] == "A-01"
    with database() as db:
        assert db.get(InventoryBalance, "balance-a").on_hand == 3
        assert db.scalar(select(func.count()).select_from(InventoryBalance)) == 1


def test_quarantined_stock_occupies_a_position_and_supplier_cannot_putaway(client):
    with database() as db:
        balance = db.get(InventoryBalance, "balance-a")
        balance.reserved = 0
        balance.unavailable = 10
        db.add(BalanceLocation(balance_id=balance.id, location_id="location-a"))
        received(db)
    post(
        client,
        login(client, "supplier"),
        "/inbound-requests/incoming/putaway",
        {"version": 1},
        403,
    )
    post(
        client,
        login(client, "admin"),
        "/inbound-requests/incoming/putaway",
        {"version": 1},
        409,
    )


def test_concurrent_receipts_cannot_claim_the_same_last_empty_position(client):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import Session
    from fastapi import HTTPException
    from app.modules.inbound.service import putaway
    from app.modules.inbound.schemas import PutawayCommand

    with database() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Row-lock allocation race is tested on PostgreSQL")
        received(db, "first")
        received(db, "second")
        engine = db.get_bind()
    barrier = Barrier(2)

    def allocate(request_id):
        with Session(engine) as session:
            request = session.scalar(
                select(InboundRequest)
                .where(InboundRequest.id == request_id)
                .with_for_update()
            )
            barrier.wait(timeout=10)
            try:
                putaway(session, request, PutawayCommand(version=1))
                session.commit()
                return 200
            except HTTPException as error:
                session.rollback()
                return error.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(allocate, ["first", "second"])) == [200, 409]
    with database() as db:
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 1
        assert db.scalar(select(func.sum(InboundPosting.quantity))) == 3
