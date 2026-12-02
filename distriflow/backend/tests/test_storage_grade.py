import pytest
from sqlalchemy import select, func
from tests.test_access import client, login
from tests.test_racks import database
from tests.test_workflow import post
from tests.test_auto_putaway import received
from app.modules.catalog.models import Sku, StorageLocation
from app.modules.inbound.models import InboundRequest
from app.modules.inventory.models import InventoryBalance, InboundPosting


def configure(db, grade, slots=2):
    first = (5 - grade) * 2 + 1
    db.get(Sku, "sku-a").storage_grade = grade
    db.get(Sku, "sku-a").base_unit = "Thùng"
    slot = db.get(StorageLocation, "location-a")
    slot.rack_row = slot.rack_bay = slot.rack_depth = 1
    slot.rack_level = first
    for number in range(1, slots):
        db.add(
            StorageLocation(
                id=f"grade-slot-{number}",
                warehouse_id="WH",
                code=f"GRADE-{number}",
                rack_row=1,
                rack_bay=number + 1,
                rack_depth=1,
                rack_level=first + 1,
            )
        )


@pytest.mark.parametrize(
    "grade,capacity", [(5, 500), (4, 600), (3, 700), (2, 800), (1, 900)]
)
@pytest.mark.parametrize("extra", [0, 1])
def test_each_grade_capacity_boundary_and_split(client, grade, capacity, extra):
    with database() as db:
        received(db, items=[("sku-a", capacity, extra)])
        configure(db, grade)
        db.commit()
    headers = login(client, "admin")
    result = post(
        client,
        headers,
        "/inbound-requests/incoming/putaway",
        {"version": 1},
        key="split",
    )
    placements = result["lines"][0]["locations"]
    assert len(placements) == 1 + extra
    assert sum(p["quantity"] for p in placements) == capacity + extra
    assert sum(p["quarantined"] for p in placements) == extra
    assert max(p["quantity"] for p in placements) <= capacity
    assert (
        post(
            client,
            headers,
            "/inbound-requests/incoming/putaway",
            {"version": 1},
            key="split",
        )
        == result
    )
    with database() as db:
        postings = db.scalars(select(InboundPosting)).all()
        assert len(postings) == 1 + extra
        assert sum(p.quantity for p in postings) == capacity + extra
        assert (
            db.scalar(select(func.sum(InventoryBalance.on_hand)))
            == 10 + capacity + extra
        )


def test_insufficient_correct_level_does_not_use_other_levels_or_post_partial_stock(
    client,
):
    with database() as db:
        received(db, items=[("sku-a", 501, 0)])
        configure(db, 5, slots=1)
        db.add(
            StorageLocation(
                id="wrong-level",
                warehouse_id="WH",
                code="WRONG",
                rack_row=1,
                rack_bay=1,
                rack_depth=1,
                rack_level=3,
            )
        )
        db.commit()
    post(
        client,
        login(client, "admin"),
        "/inbound-requests/incoming/putaway",
        {"version": 1},
        409,
    )
    with database() as db:
        assert db.scalar(select(func.count()).select_from(InboundPosting)) == 0
        assert db.get(InboundRequest, "incoming").status == "received"
        assert db.scalar(select(func.sum(InventoryBalance.on_hand))) == 10


def test_unclassified_sku_needs_admin_classification(client):
    with database() as db:
        received(db)
        db.get(Sku, "sku-a").storage_grade = None
        db.commit()
    post(
        client,
        login(client, "admin"),
        "/inbound-requests/incoming/putaway",
        {"version": 1},
        422,
    )


@pytest.mark.parametrize("grade", [0, 6, True, 2.5, "5"])
def test_invalid_grade_rejected(client, grade):
    post(
        client,
        login(client, "admin"),
        "/supply-relationships/by-code",
        {
            "supplier_id": "supplier-a",
            "sku_code": "NEW-GRADE",
            "product_name": "Hàng thử",
            "storage_grade": grade,
        },
        422,
    )


def test_existing_product_can_be_classified_but_not_silently_reclassified(client):
    from tests.test_distribution import register

    headers = login(client, "admin")
    relation = register(client, headers)
    body = {
        "supplier_id": "supplier-a",
        "sku_code": "DIST-01",
        "product_name": "Tên do admin nhập",
        "storage_grade": 3,
    }
    post(client, headers, "/supply-relationships/by-code", body, 409)
    with database() as db:
        db.get(Sku, relation["sku_id"]).storage_grade = None
        db.commit()
    post(client, headers, "/supply-relationships/by-code", body, 201)
    product = next(
        s for s in client.get("/api/v1/skus").json() if s["id"] == relation["sku_id"]
    )
    assert product["storageGrade"] == 3
    assert product["storageLevels"] == [5, 6]
    assert product["positionCapacity"] == 700


def test_graded_product_cannot_bypass_policy_with_manual_position(client):
    with database() as db:
        received(db)
    post(
        client,
        login(client, "admin"),
        "/inbound-requests/incoming/putaway",
        {"version": 1, "location_id": "location-a"},
        422,
    )


def test_multiple_split_lines_never_reuse_a_slot_and_preserve_quarantine(client):
    with database() as db:
        db.add(
            Sku(
                id="sku-c",
                code="SKU-C",
                name="Hàng C",
                base_unit="Thùng",
                owner_id="retailer-a",
            )
        )
        db.flush()
        received(db, items=[("sku-a", 0, 1001), ("sku-c", 501, 0)])
        configure(db, 5, slots=5)
        db.commit()
    result = post(
        client,
        login(client, "admin"),
        "/inbound-requests/incoming/putaway",
        {"version": 1},
    )
    places = [p for line in result["lines"] for p in line["locations"]]
    assert len(places) == 5
    assert len({p["code"] for p in places}) == 5
    assert sum(p["quantity"] for p in places) == 1502
    assert sum(p["quarantined"] for p in places) == 1001


def test_grade_migration_preserves_existing_receipt_postings(client, monkeypatch):
    import importlib
    from alembic.operations import Operations
    from alembic.migration import MigrationContext
    from app.modules.inbound.models import InboundLine

    migration = importlib.import_module("migrations.versions.20261128_06_storage_grade")
    with database() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Migration preservation requires PostgreSQL")
        received(db)
        db.add(
            InboundPosting(
                id="before-migration",
                line_id="incoming-0",
                balance_id="balance-a",
                quantity=3,
                quarantined=0,
            )
        )
        db.flush()
        ops = Operations(MigrationContext.configure(db.connection()))
        ops.drop_constraint(
            "uq_inbound_posting_line_balance", "inbound_postings", type_="unique"
        )
        ops.create_unique_constraint(
            "inbound_postings_line_id_key", "inbound_postings", ["line_id"]
        )
        ops.drop_column("skus", "storage_grade")
        monkeypatch.setattr(migration, "op", ops)
        migration.upgrade()
        db.expire_all()
        assert db.get(Sku, "sku-a").storage_grade is None
        assert db.get(InboundPosting, "before-migration").quantity == 3
        assert db.get(InventoryBalance, "balance-a").on_hand == 10
        assert db.get(InboundLine, "incoming-0").good == 3
        db.commit()
