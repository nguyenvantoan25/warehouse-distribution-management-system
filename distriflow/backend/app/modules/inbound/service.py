from app.core.warehouse import warehouse_name, central_warehouse_id
import uuid
from fastapi import HTTPException
from sqlalchemy import select, update
from app.modules.catalog.models import (
    Sku,
    Organization,
    StorageLocation,
    SupplyRelationship,
)
from app.modules.catalog.service import (
    warehouse,
    supplier_scope,
    validate_lines,
    memberships,
)
from app.modules.inventory.models import (
    InventoryBalance,
    Warehouse,
    BalanceLocation,
    InboundPosting,
)
from .models import InboundRequest, InboundLine


def scoped(db, user):
    query = select(InboundRequest).join(
        Warehouse, Warehouse.id == InboundRequest.warehouse_id
    )
    if user.role == "SUPPLIER" and not warehouse_name(db):
        query = query.where(
            Warehouse.owner_id.in_(
                select(SupplyRelationship.owner_id).where(
                    SupplyRelationship.supplier_id.in_(memberships(db, user))
                )
            )
        )
    else:
        query = query.where(Warehouse.id == central_warehouse_id(db))
    if user.role == "SUPPLIER":
        query = query.where(InboundRequest.supplier_id.in_(memberships(db, user)))
    elif user.role == "RETAILER_OWNER":
        query = query.where(InboundRequest.owner_id.in_(memberships(db, user)))
    return query


def get_request(db, user, request_id):
    result = db.scalar(
        scoped(db, user).where(InboundRequest.id == request_id).with_for_update()
    )
    if not result:
        raise HTTPException(404, "Không tìm thấy yêu cầu nhập trong phạm vi của bạn")
    return result


def dto(db, request):
    from app.modules.inventory.carton_service import progress, inbound_counts
    owner = db.get(Organization, request.owner_id)
    supplier = db.get(Organization, request.supplier_id)
    lines = db.scalars(
        select(InboundLine).where(InboundLine.request_id == request.id)
    ).all()
    assigned = {}
    for line_id, code, quantity, quarantined in db.execute(
        select(
            InboundPosting.line_id,
            StorageLocation.code,
            InboundPosting.quantity,
            InboundPosting.quarantined,
        )
        .join(BalanceLocation, BalanceLocation.balance_id == InboundPosting.balance_id)
        .join(StorageLocation, StorageLocation.id == BalanceLocation.location_id)
        .where(InboundPosting.line_id.in_([line.id for line in lines]))
        .order_by(StorageLocation.code)
    ).all():
        assigned.setdefault(line_id, []).append(
            {"code": code, "quantity": quantity, "quarantined": quarantined}
        )
    return {
        "id": request.id,
        "code": request.code,
        "ownerId": request.owner_id,
        "ownerName": owner.name,
        "supplierId": request.supplier_id,
        "supplierName": supplier.name,
        "warehouseId": request.warehouse_id,
        "warehouseName": db.get(Warehouse, request.warehouse_id).name,
        "status": request.status,
        "version": request.version,
        "cartonTracking": request.carton_tracking,
        "cartonProgress": progress(db, request, "inbound") if request.carton_tracking else None,
        "note": request.note,
        "createdAt": request.created_at.isoformat() + "Z",
        "lines": [
            {
                "id": line.id,
                "skuId": line.sku_id,
                "skuCode": db.get(Sku, line.sku_id).code,
                "skuName": db.get(Sku, line.sku_id).name,
                "unit": db.get(Sku, line.sku_id).base_unit,
                "quantity": line.quantity,
                "scannedGood": inbound_counts(db, line).get("received", 0) if request.carton_tracking and request.status == "approved" else line.good,
                "scannedQuarantined": inbound_counts(db, line).get("quarantined", 0) if request.carton_tracking and request.status == "approved" else line.quarantined,
                "good": line.good,
                "quarantined": line.quarantined,
                "locationCode": ", ".join(p["code"] for p in assigned.get(line.id, []))
                or None,
                "locations": assigned.get(line.id, []),
            }
            for line in lines
        ],
    }


def create(db, user, cmd):
    target_warehouse = warehouse(db, user, cmd.warehouse_id)
    owner_id = cmd.owner_id or target_warehouse.owner_id
    if not owner_id:
        raise HTTPException(
            422, "Kho chưa có danh mục hàng cung ứng; admin cần khai báo sản phẩm trước"
        )
    if target_warehouse.owner_id and owner_id != target_warehouse.owner_id:
        raise HTTPException(
            422, "Phiếu nhập mới phải thuộc kho, không chọn đại lý làm chủ hàng"
        )
    validate_lines(db, owner_id, cmd.lines)
    supplier_scope(
        db, user, cmd.supplier_id, owner_id, [line.sku_id for line in cmd.lines]
    )
    return persist(db, cmd, owner_id)


def create_from_supplier(db, user, cmd):
    from .supplier_intake import configuration
    from .schemas import InboundCreate

    supplier, target, products = configuration(db, user)
    allowed = {sku.id for sku in products}
    if any(line.sku_id not in allowed for line in cmd.lines):
        raise HTTPException(403, "Mặt hàng chưa được admin cấp cho nhà cung cấp này")
    validate_lines(db, target.owner_id, cmd.lines)
    resolved = InboundCreate(
        supplier_id=supplier.id,
        warehouse_id=target.id,
        owner_id=target.owner_id,
        lines=cmd.lines,
    )
    return persist(db, resolved, target.owner_id)


def persist(db, cmd, owner_id):
    request = InboundRequest(
        code="NK-" + uuid.uuid4().hex[:12].upper(),
        supplier_id=cmd.supplier_id,
        owner_id=owner_id,
        warehouse_id=cmd.warehouse_id,
    )
    db.add(request)
    db.flush()
    db.add_all(
        [
            InboundLine(
                request_id=request.id, sku_id=line.sku_id, quantity=line.quantity
            )
            for line in cmd.lines
        ]
    )
    db.flush()
    from app.modules.inventory.carton_service import generate
    generate(db, request, db.scalars(select(InboundLine).where(InboundLine.request_id == request.id)).all())
    return dto(db, request)


def state(request, cmd, expected):
    if request.version != cmd.version or request.status != expected:
        raise HTTPException(409, "Yêu cầu nhập đã thay đổi hoặc sai bước xử lý")


def review(db, request, cmd):
    state(request, cmd, "submitted")
    if not cmd.accepted and not cmd.note.strip():
        raise HTTPException(422, "Cần lý do từ chối")
    request.status = "approved" if cmd.accepted else "rejected"
    request.note = cmd.note
    request.version += 1


def receive(db, request, cmd):
    state(request, cmd, "approved")
    lines = db.scalars(
        select(InboundLine).where(InboundLine.request_id == request.id)
    ).all()
    submitted = {line.line_id: line for line in cmd.lines}
    if len(submitted) != len(cmd.lines) or set(submitted) != {
        line.id for line in lines
    }:
        raise HTTPException(422, "Phải kiểm nhận đủ các dòng hàng, không trùng dòng")
    for line in lines:
        received = submitted[line.id]
        if request.carton_tracking:
            from app.modules.inventory.carton_service import check_received
            check_received(db, line, received.good, received.quarantined)
        if received.good + received.quarantined > line.quantity:
            raise HTTPException(422, "Tổng lượng kiểm nhận không được vượt kế hoạch")
        if (
            received.good != line.quantity or received.quarantined
        ) and not cmd.note.strip():
            raise HTTPException(422, "Cần ghi lý do thiếu hoặc hàng cách ly")
        line.good = received.good
        line.quarantined = received.quarantined
    request.status = "received"
    request.note = cmd.note
    request.version += 1


def putaway(db, request, cmd):
    state(request, cmd, "received")
    from .putaway_service import lock_warehouse, plan_putaway

    # All putaway writers, including legacy manual commands, serialize per warehouse.
    lock_warehouse(db, request.warehouse_id)
    lines = db.scalars(
        select(InboundLine)
        .where(InboundLine.request_id == request.id)
        .order_by(InboundLine.sku_id, InboundLine.id)
    ).all()
    received = [line for line in lines if line.good + line.quarantined > 0]
    if request.carton_tracking:
        from .sku_putaway import plan as carton_slot_plan
        plan = carton_slot_plan(db, request.warehouse_id, received, cmd.location_id)
    else:
        plan = plan_putaway(db, request.warehouse_id, received, cmd.location_id)
    for line, location, quantity, quarantined in plan:
        sku = db.get(Sku, line.sku_id)
        balance = db.scalar(
            select(InventoryBalance)
            .join(BalanceLocation, BalanceLocation.balance_id == InventoryBalance.id)
            .where(
                InventoryBalance.owner_id == request.owner_id,
                InventoryBalance.sku_code == sku.code,
                InventoryBalance.warehouse_id == request.warehouse_id,
                BalanceLocation.location_id == location.id,
            )
            .with_for_update()
        )
        if not balance:
            balance = InventoryBalance(
                owner_id=request.owner_id,
                sku_code=sku.code,
                warehouse_id=request.warehouse_id,
                on_hand=0,
                reserved=0,
                unavailable=0,
            )
            db.add(balance)
            db.flush()
            db.add(BalanceLocation(balance_id=balance.id, location_id=location.id))
        db.execute(
            update(InventoryBalance)
            .where(InventoryBalance.id == balance.id)
            .values(
                on_hand=InventoryBalance.on_hand + quantity,
                unavailable=InventoryBalance.unavailable + quarantined,
            )
        )
        db.add(
            InboundPosting(
                line_id=line.id,
                balance_id=balance.id,
                quantity=quantity,
                quarantined=quarantined,
            )
        )
        if request.carton_tracking:
            from app.modules.inventory.carton_service import place
            place(db, line, location, balance, quarantined)
    request.status = "stocked"
    request.version += 1
