"""One scanned carton per unit slot; caller holds the warehouse row lock."""
from fastapi import HTTPException
from sqlalchemy import select
from app.modules.catalog.models import Sku, StorageLocation
from app.modules.catalog.storage_policy import storage_policy
from app.modules.inventory.models import InventoryBalance, BalanceLocation
from app.modules.inventory.carton_models import Carton


def plan(db, warehouse_id, lines, location_id=None):
    if location_id:
        raise HTTPException(422, "Mỗi Thùng tự xếp một ô; không chọn vị trí thủ công")
    result, selected = [], set()
    occupied = select(BalanceLocation.location_id).join(InventoryBalance,
        InventoryBalance.id == BalanceLocation.balance_id).where(InventoryBalance.on_hand > 0)
    active = select(Carton.slot_id).where(Carton.slot_id.is_not(None))
    for line in lines:
        sku = db.get(Sku, line.sku_id)
        policy = storage_policy(sku.storage_grade)
        if not policy:
            raise HTTPException(422, f"SKU {sku.code} cần cấp lưu kho 1–5")
        cartons = db.scalars(select(Carton).where(Carton.inbound_line_id == line.id,
            Carton.inbound_scanned_at.is_not(None), Carton.balance_id.is_(None),
            Carton.state.in_(["received", "quarantined"])).order_by(Carton.code).with_for_update()).all()
        if len(cartons) != line.good + line.quarantined or sum(c.state == "quarantined" for c in cartons) != line.quarantined:
            raise HTTPException(409, "Danh sách Thùng kiểm nhận không khớp; chưa ghi tăng tồn")
        slots = db.scalars(select(StorageLocation).where(StorageLocation.warehouse_id == warehouse_id,
            StorageLocation.layout_version == 2, StorageLocation.is_blocked.is_(False), StorageLocation.rack_level.in_(policy["levels"]),
            StorageLocation.id.not_in(occupied), StorageLocation.id.not_in(active),
            StorageLocation.id.not_in(selected)).order_by(StorageLocation.rack_row,
            StorageLocation.rack_bay).limit(len(cartons)).with_for_update()).all()
        if len(slots) != len(cartons):
            raise HTTPException(409, f"SKU {sku.code} cần {len(cartons)} ô trống tại tầng {policy['levels'][0]} "
                f"(1 Thùng/ô), hiện còn {len(slots)} ô. Khai báo đủ 10.000 vị trí trong Bản đồ kho nếu chưa có; chưa ghi tăng tồn")
        for carton, slot in zip(cartons, slots):
            selected.add(slot.id)
            result.append((line, slot, 1, int(carton.state == "quarantined")))
    return result
