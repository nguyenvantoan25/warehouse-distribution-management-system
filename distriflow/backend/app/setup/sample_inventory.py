"""Explicit, opt-in sample inventory. Never imported or run during application startup."""

import argparse
import json
from sqlalchemy import select
from app.core.commands import AuditLog, execute
from app.core.database import SessionLocal
from app.modules.auth.models import User
from app.modules.catalog.models import Organization, PartnerMembership, Sku
from app.modules.catalog.schemas import SupplyCodeCreate
from app.modules.catalog.service import create_supply_by_code
from app.modules.inventory.models import Warehouse
from app.modules.inbound import service as inbound
from app.modules.inbound.models import InboundRequest
from app.modules.inbound.schemas import (
    InboundCreate,
    ReviewCommand,
    ReceiveCommand,
    PutawayCommand,
)

BATCH = "retailer-sample-20261202-v1"
SAMPLE_PRODUCTS = [
    {
        "code": "MAU-NUOC-500",
        "name": "Nước uống đóng chai 500 ml (Mẫu)",
        "base_unit": "Thùng",
        "storage_grade": 5,
        "quantity": 1200,
    },
    {
        "code": "MAU-SUA-180",
        "name": "Sữa hộp 180 ml (Mẫu)",
        "base_unit": "Thùng",
        "storage_grade": 4,
        "quantity": 900,
    },
    {
        "code": "MAU-DAU-1L",
        "name": "Dầu ăn chai 1 lít (Mẫu)",
        "base_unit": "Thùng",
        "storage_grade": 3,
        "quantity": 700,
    },
    {
        "code": "MAU-CAFE-500",
        "name": "Cà phê gói 500 g (Mẫu)",
        "base_unit": "Thùng",
        "storage_grade": 2,
        "quantity": 800,
    },
    {
        "code": "MAU-BANH-400",
        "name": "Bánh quy hộp 400 g (Mẫu)",
        "base_unit": "Thùng",
        "storage_grade": 1,
        "quantity": 900,
    },
    {
        "code": "MAU-GIAT-3KG",
        "name": "Nước giặt can 3 kg (Mẫu)",
        "base_unit": "Thùng",
        "storage_grade": 5,
        "quantity": 450,
    },
]


def install_samples(db, admin_username, retailer_username, warehouse_id):
    target = db.scalar(
        select(Warehouse).where(Warehouse.id == warehouse_id).with_for_update()
    )
    admin = db.scalar(
        select(User).where(User.username == admin_username).with_for_update()
    )
    retailer = db.scalar(
        select(User).where(User.username == retailer_username).with_for_update()
    )
    if (
        not target
        or not admin
        or admin.role != "WAREHOUSE_ADMIN"
        or not admin.active
        or admin.deleted_at
        or admin.warehouse_scope != target.name
    ):
        raise ValueError("Admin hoặc kho không hợp lệ; chưa thêm dữ liệu mẫu")
    if (
        not retailer
        or retailer.role != "RETAILER_OWNER"
        or not retailer.active
        or retailer.deleted_at
    ):
        raise ValueError("Tài khoản đại lý không hợp lệ; chưa thêm dữ liệu mẫu")
    if retailer.warehouse_scope not in {"", target.name}:
        raise ValueError("Không tự đổi đại lý sang kho khác")

    payload = {
        "sample": True,
        "batch": BATCH,
        "warehouse_id": target.id,
        "retailer_id": retailer.id,
        "products": SAMPLE_PRODUCTS,
    }

    def apply():
        if db.scalar(
            select(Sku.id).where(Sku.code.in_([p["code"] for p in SAMPLE_PRODUCTS]))
        ):
            raise ValueError(
                "Mã SKU mẫu đã tồn tại nhưng không có receipt của batch này; không ghi đè hoặc nhập trùng"
            )
        linked = db.scalars(
            select(Organization)
            .join(
                PartnerMembership, PartnerMembership.organization_id == Organization.id
            )
            .where(
                PartnerMembership.user_id == retailer.id,
                Organization.kind == "RETAILER",
                Organization.active.is_(True),
            )
        ).all()
        before_scope = {
            "warehouseScope": retailer.warehouse_scope,
            "organizationIds": [o.id for o in linked],
        }
        if not linked:
            dealer = Organization(name="Đại lý bán lẻ (Mẫu)", kind="RETAILER")
            db.add(dealer)
            db.flush()
            db.add(PartnerMembership(user_id=retailer.id, organization_id=dealer.id))
            linked = [dealer]
        retailer.warehouse_scope = target.name
        db.add(
            AuditLog(
                actor_id="local-sample-data",
                object_id=retailer.id,
                action="sample.retailer.configure",
                before=before_scope,
                after={
                    "sample": True,
                    "warehouseScope": target.name,
                    "organizationIds": [o.id for o in linked],
                    "passwordUnchanged": True,
                },
            )
        )
        supplier = Organization(
            name="Nhà cung cấp tổng hợp (Mẫu)",
            kind="SUPPLIER",
            supplied_goods="Dữ liệu mẫu: đồ uống, sữa, thực phẩm và hàng gia dụng; không phải nguồn hàng thực tế.",
        )
        db.add(supplier)
        db.flush()
        sku_ids = []
        for p in SAMPLE_PRODUCTS:
            relation = create_supply_by_code(
                db,
                SupplyCodeCreate(
                    supplier_id=supplier.id,
                    sku_code=p["code"],
                    product_name=p["name"],
                    storage_grade=p["storage_grade"],
                ),
                admin,
            )
            sku_ids.append(relation["sku_id"])
        cmd = InboundCreate(
            supplier_id=supplier.id,
            warehouse_id=target.id,
            owner_id=target.owner_id,
            lines=[
                {"sku_id": sku_id, "quantity": p["quantity"]}
                for sku_id, p in zip(sku_ids, SAMPLE_PRODUCTS)
            ],
        )
        # Maintenance fixture uses domain validation, not an admin-facing create endpoint.
        submitted = inbound.create(db, admin, cmd)
        request = db.get(InboundRequest, submitted["id"])
        note = (
            "DỮ LIỆU MẪU được người dùng yêu cầu để thử cổng đại lý; không phải số tồn thực tế. "
            + BATCH
        )
        request.note = note

        def record(action, before):
            db.flush()
            result = inbound.dto(db, request)
            db.add(
                AuditLog(
                    actor_id="local-sample-data",
                    object_id=request.id,
                    action=action,
                    before=before,
                    after={**result, "sample": True},
                )
            )
            return result

        previous = record("sample.inbound.submitted", {})
        inbound.review(
            db,
            request,
            ReviewCommand(version=request.version, accepted=True, note=note),
        )
        previous = record("sample.inbound.review", previous)
        inbound.receive(
            db,
            request,
            ReceiveCommand(
                version=request.version,
                note=note,
                lines=[
                    {"line_id": line["id"], "good": line["quantity"], "quarantined": 0}
                    for line in previous["lines"]
                ],
            ),
        )
        previous = record("sample.inbound.receive", previous)
        inbound.putaway(db, request, PutawayCommand(version=request.version))
        result = record("sample.inbound.putaway", previous)
        return {
            "id": BATCH + ":" + target.id,
            "sample": True,
            "warehouseId": target.id,
            "supplierId": supplier.id,
            "retailerId": retailer.id,
            "receipt": result,
            "products": len(SAMPLE_PRODUCTS),
            "totalCartons": sum(p["quantity"] for p in SAMPLE_PRODUCTS),
        }

    return execute(
        db,
        "local-sample-data",
        BATCH + ":" + target.id,
        "sample.inventory.install",
        target.id,
        payload,
        {},
        apply,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Explicitly write sample records to the configured database",
    )
    parser.add_argument("--admin")
    parser.add_argument("--retailer")
    parser.add_argument("--warehouse-id")
    args = parser.parse_args()
    if not args.apply:
        print(
            json.dumps(
                {"dryRun": True, "sample": True, "products": SAMPLE_PRODUCTS},
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if not all([args.admin, args.retailer, args.warehouse_id]):
        parser.error("--apply requires --admin, --retailer and --warehouse-id")
    with SessionLocal() as db:
        result = install_samples(db, args.admin, args.retailer, args.warehouse_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
