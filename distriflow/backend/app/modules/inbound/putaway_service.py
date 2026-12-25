"""Plan the entire receipt before posting stock; never spill into another grade."""

from fastapi import HTTPException
from sqlalchemy import select
from app.modules.catalog.models import StorageLocation, Sku
from app.modules.catalog.storage_policy import legacy_storage_policy as storage_policy
from app.modules.inventory.models import Warehouse, InventoryBalance, BalanceLocation


def lock_warehouse(db, warehouse_id):
    record = db.scalar(
        select(Warehouse).where(Warehouse.id == warehouse_id).with_for_update()
    )
    if not record:
        raise HTTPException(404, "Không tìm thấy kho nhận")
    return record


def empty_positions(db, warehouse_id, count, levels=None, excluded=()):
    from app.modules.inventory.carton_models import SkuLocation
    if not count:
        return []
    occupied = (
        select(BalanceLocation.location_id)
        .join(InventoryBalance, InventoryBalance.id == BalanceLocation.balance_id)
        .where(InventoryBalance.on_hand > 0)
    )
    locations = db.scalars(
        select(StorageLocation)
        .where(
            StorageLocation.warehouse_id == warehouse_id,
            StorageLocation.layout_version == 1,
            StorageLocation.is_blocked.is_(False),
            StorageLocation.id.not_in(occupied),
            StorageLocation.id.not_in(excluded),
            StorageLocation.id.not_in(select(SkuLocation.location_id)),
            StorageLocation.rack_level.in_(levels) if levels else True,
        )
        .order_by(
            StorageLocation.rack_level.asc().nullslast(),
            StorageLocation.rack_row.asc().nullslast(),
            StorageLocation.rack_bay.asc().nullslast(),
            StorageLocation.code,
            StorageLocation.id,
        )
        .limit(count)
        .with_for_update()
    ).all()
    if len(locations) < count:
        raise HTTPException(
            409,
            "Không đủ vị trí trống để xếp toàn bộ phiếu; chưa ghi tăng tồn. Nếu kho chưa khai báo vị trí, vào Tồn kho → Bản đồ 800 vị trí để khởi tạo trước, rồi xác nhận lại",
        )
    return locations


def plan_putaway(db, warehouse_id, lines, location_id=None):
    plan = []
    selected = set()
    for line in lines:
        sku = db.get(Sku, line.sku_id)
        policy = storage_policy(sku.storage_grade)
        total = line.good + line.quarantined
        if location_id is not None:
            if policy:
                raise HTTPException(
                    422,
                    "SKU đã phân cấp phải dùng tự động xếp kho; không chọn vị trí thủ công",
                )
            location = db.get(StorageLocation, location_id)
            if not location or location.warehouse_id != warehouse_id:
                raise HTTPException(422, "Vị trí không thuộc kho kiểm nhận")
            if location.is_blocked:
                raise HTTPException(409, "Vị trí đã khóa; không thể xếp hàng mới")
            if location.layout_version != 1:
                raise HTTPException(409, "Phiếu cũ không được ghi tồn gộp vào ô một Thùng; cần đối chiếu riêng")
            plan.append((line, location, total, line.quarantined))
            continue
        if not policy:
            raise HTTPException(
                422,
                f"SKU {sku.code} chưa có cấp lưu kho. Admin cần khai báo cấp 1–5 trong Quan hệ cung ứng theo SKU",
            )
        capacity = policy["capacity"]
        count = (total + capacity - 1) // capacity
        try:
            locations = empty_positions(
                db, warehouse_id, count, policy["levels"], selected
            )
        except HTTPException as exc:
            if exc.status_code != 409:
                raise
            raise HTTPException(
                409,
                f"SKU {sku.code} cấp {sku.storage_grade} cần {count} vị trí trống tại tầng {policy['levels'][0]}–{policy['levels'][1]} ({capacity} Thùng/vị trí). Không đủ chỗ; chưa ghi tăng tồn",
            ) from exc
        good = line.good
        for location in locations:
            quantity = min(total, capacity)
            good_here = min(good, quantity)
            plan.append((line, location, quantity, quantity - good_here))
            good -= good_here
            total -= quantity
            selected.add(location.id)
    return plan
