"""Per-carton commands run inside the existing document transaction/record lock."""
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select, func
from app.core.commands import utcnow
from app.modules.catalog.models import Sku
from app.modules.inbound.models import InboundLine
from app.modules.outbound.models import OutboundLine, OutboundTask, PackageItem
from app.modules.dispatch.models import Package
from .carton_models import Carton


def document_cartons(request, kind):
    line = InboundLine if kind == "inbound" else OutboundLine
    column = Carton.inbound_line_id if kind == "inbound" else Carton.outbound_line_id
    return select(Carton).join(line, line.id == column).where(line.request_id == request.id)


def progress(db, request, kind):
    query = document_cartons(request, kind).subquery()
    scanned = query.c.inbound_scanned_at if kind == "inbound" else query.c.outbound_scanned_at
    total = db.scalar(select(func.count()).select_from(query))
    count = db.scalar(select(func.count()).select_from(query).where(scanned.is_not(None)))
    return {"total": total, "scanned": count}


def page(db, request, kind, offset, limit):
    query = document_cartons(request, kind)
    records = db.scalars(query.order_by(Carton.code).offset(offset).limit(limit)).all()
    skus = {sku.id: sku for sku in db.scalars(select(Sku).where(Sku.id.in_({c.sku_id for c in records}))).all()}
    return {**progress(db, request, kind), "items": [{
        "code": c.code, "skuCode": skus[c.sku_id].code, "skuName": skus[c.sku_id].name,
        "state": c.state,
        "scanned": (c.inbound_scanned_at if kind == "inbound" else c.outbound_scanned_at) is not None,
    } for c in records]}


def generate(db, request, lines):
    if sum(line.quantity for line in lines) > 10000:
        raise HTTPException(422, "Mỗi phiếu tối đa 10.000 Thùng để cấp mã riêng")
    for line in lines:
        if db.get(Sku, line.sku_id).base_unit != "Thùng":
            raise HTTPException(422, "Phiếu mới quản lý từng Thùng; SKU phải dùng đơn vị Thùng")
        db.add_all([Carton(code="TH-" + uuid4().hex.upper(), sku_id=line.sku_id,
                           warehouse_id=request.warehouse_id, inbound_line_id=line.id)
                    for _ in range(line.quantity)])
    db.flush()


def scan(db, request, cmd, user, kind):
    expected = "approved"
    if not request.carton_tracking or request.status != expected or request.version != cmd.version:
        raise HTTPException(409, "Phiếu chưa ở bước quét Thùng hoặc phiên bản đã thay đổi")
    carton = db.scalar(document_cartons(request, kind).where(Carton.code == cmd.code).with_for_update())
    if not carton:
        raise HTTPException(422, "Mã Thùng không thuộc phiếu hoặc chưa được cấp phát")
    if kind == "inbound":
        if carton.inbound_scanned_at is not None:
            raise HTTPException(409, "Thùng đã quét nhập; không tính trùng")
        carton.inbound_scanned_at = utcnow()
        carton.inbound_scanned_by = user.id
        carton.state = "quarantined" if cmd.condition == "quarantined" else "received"
    else:
        if cmd.condition != "good":
            raise HTTPException(422, "Không quét xuất Thùng cách ly")
        if carton.state != "reserved" or carton.outbound_scanned_at is not None:
            raise HTTPException(409, "Thùng không còn được giữ hoặc đã quét xuất; không tính trùng")
        carton.outbound_scanned_at = utcnow()
        carton.outbound_scanned_by = user.id
    request.version += 1
    db.flush()


def check_received(db, line, good, quarantined):
    if good + quarantined != line.quantity:
        raise HTTPException(409, "Phải quét đủ từng Thùng theo kế hoạch; thiếu hàng cần xử lý trước, không nhập một phần")
    rows = db.execute(select(Carton.state, func.count()).where(
        Carton.inbound_line_id == line.id, Carton.inbound_scanned_at.is_not(None)
    ).group_by(Carton.state)).all()
    counts = dict(rows)
    if counts.get("received", 0) != good or counts.get("quarantined", 0) != quarantined:
        raise HTTPException(409, "Số kiểm nhận phải bằng số mã Thùng đã quét đạt/cách ly; không lấy số dự kiến làm thực nhận")


def inbound_counts(db, line):
    return dict(db.execute(select(Carton.state, func.count()).where(
        Carton.inbound_line_id == line.id, Carton.inbound_scanned_at.is_not(None)
    ).group_by(Carton.state)).all())


def place(db, line, location, balance, quarantined):
    carton = db.scalar(select(Carton).where(Carton.inbound_line_id == line.id,
        Carton.inbound_scanned_at.is_not(None), Carton.balance_id.is_(None),
        Carton.state == ("quarantined" if quarantined else "received"))
        .order_by(Carton.code).limit(1).with_for_update())
    if not carton or location.layout_version != 2:
        raise HTTPException(409, "Thùng hoặc ô một Thùng không hợp lệ; chưa ghi tăng tồn")
    carton.location_id = carton.slot_id = location.id
    carton.balance_id = balance.id
    carton.state = "quarantined" if quarantined else "stocked"
    db.flush()


def reserve(db, line, balance, quantity):
    cartons = db.scalars(select(Carton).where(Carton.balance_id == balance.id,
        Carton.state == "stocked", Carton.outbound_line_id.is_(None)
    ).order_by(Carton.code).limit(quantity).with_for_update()).all()
    if len(cartons) != quantity:
        raise HTTPException(409, "Chưa đủ Thùng có mã riêng để xuất. Tồn cũ chưa định danh không được tự tạo mã hoặc xác nhận quét")
    for carton in cartons:
        carton.state = "reserved"
        carton.outbound_line_id = line.id


def check_picked(db, request):
    for line in db.scalars(select(OutboundLine).where(OutboundLine.request_id == request.id)).all():
        count = db.scalar(select(func.count()).select_from(Carton).where(
            Carton.outbound_line_id == line.id, Carton.state == "reserved", Carton.outbound_scanned_at.is_not(None)))
        if count != line.quantity:
            raise HTTPException(409, "Chưa quét đủ từng Thùng của phiếu xuất; không thể xác nhận soạn xong")


def pack(db, request, task, lines):
    check_picked(db, request)
    for line in lines:
        for carton in db.scalars(select(Carton).where(Carton.outbound_line_id == line.id).order_by(Carton.code)).all():
            package = Package(task_id=task.id, code=carton.code)
            db.add(package)
            db.flush()
            db.add(PackageItem(package_id=package.id, line_id=line.id, quantity=1))


def release(db, line_id):
    for carton in db.scalars(select(Carton).where(Carton.outbound_line_id == line_id).with_for_update()).all():
        carton.state = "stocked"
        carton.outbound_line_id = None
        carton.outbound_scanned_at = None
        carton.outbound_scanned_by = None


def issue(db, task_id):
    from app.modules.outbound.models import OutboundRequest
    request = db.scalar(select(OutboundRequest).join(OutboundTask, OutboundTask.request_id == OutboundRequest.id).where(OutboundTask.task_id == task_id))
    if not request or not request.carton_tracking:
        return
    check_picked(db, request)
    for carton in db.scalars(document_cartons(request, "outbound").with_for_update()).all():
        carton.state = "issued"
        carton.slot_id = None
