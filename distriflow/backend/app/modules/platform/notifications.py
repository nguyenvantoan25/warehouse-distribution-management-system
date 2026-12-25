"""In-app inbox projected from committed events; never exposes audit payloads or changes stock."""
from app.core.warehouse import warehouse_name
from datetime import timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session
from app.core.commands import AuditLog
from app.core.database import get_db
from app.modules.auth.access import current_user, ROLE_ACCESS
from app.modules.auth.models import User
from app.modules.inbound import service as inbound
from app.modules.outbound import service as outbound
from app.modules.outbound.models import OutboundTask
from app.modules.dispatch.models import PickupTask
from .notification_models import NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])
LABELS = {
    "inbound.supplier-submit": "Yêu cầu nhập mới", "inbound.create": "Yêu cầu nhập mới",
    "inbound.review": "Kết quả duyệt nhập", "inbound.receive": "Đã kiểm nhận hàng nhập",
    "inbound.putaway": "Đã nhập kho", "outbound.create": "Yêu cầu xuất mới",
    "outbound.approve": "Đã duyệt và giữ hàng", "outbound.pick": "Đã soạn hàng",
    "outbound.pack": "Đã đóng kiện", "outbound.cancel": "Đã hủy yêu cầu xuất",
    "assign": "Phân công shipper", "respond": "Shipper phản hồi nhiệm vụ",
    "arrive": "Shipper đã đến kho", "shipper-confirm": "Shipper xác nhận nhận hàng",
    "warehouse-confirm": "Kho xác nhận bàn giao",
    "delivery.destination-arrive": "Shipper đã đến đại lý",
    "delivery.delivery-confirm": "Shipper xác nhận đã giao hàng",
    "delivery.confirm-receipt": "Đại lý xác nhận đã nhận hàng",
}


def visible_objects(db, user):
    access = ROLE_ACCESS.get(user.role, set())
    objects = {}
    if "inbound.read" in access:
        prefix = "/supplier/inbounds" if user.role == "SUPPLIER" else "/admin/inbounds"
        for doc in db.scalars(inbound.scoped(db, user)):
            objects[doc.id] = (doc.code, f"{prefix}?request={doc.id}")
    if "outbound.read" in access:
        prefix = "/retailer/outbounds" if user.role == "RETAILER_OWNER" else "/admin/outbounds"
        for doc in db.scalars(outbound.scoped(db, user)):
            target = (doc.code, f"{prefix}?request={doc.id}")
            objects[doc.id] = target
            link = db.get(OutboundTask, doc.id)
            if link:
                objects[link.task_id] = target
    if access.intersection({"tasks.read", "tasks.read.own"}):
        query = select(PickupTask).where(PickupTask.shipper_id == user.id) if user.role == "SHIPPER" else select(PickupTask).where(PickupTask.warehouse_name == warehouse_name(db))
        for task in db.scalars(query):
            to = f"/shipper/tasks?task={task.id}" if user.role == "SHIPPER" else f"/admin/handovers/{task.id}"
            objects[task.id] = (task.code, to)
    return objects


def events_query(objects, user):
    return select(AuditLog).where(AuditLog.object_id.in_(objects), AuditLog.action.in_(LABELS), AuditLog.actor_id != user.id)


def message(log):
    if log.action == "inbound.review":
        result = {"approved": "Đã duyệt", "rejected": "Đã từ chối"}.get(log.after.get("status"))
        if result:
            return f"{LABELS[log.action]} · {result}"
    return LABELS[log.action]


@router.get("")
def inbox(response: Response, offset: int = Query(0, ge=0, le=100000), limit: int = Query(20, ge=1, le=50), db: Session = Depends(get_db), user: User = Depends(current_user)):
    response.headers["Cache-Control"] = "no-store, private"
    objects = visible_objects(db, user)
    query = events_query(objects, user)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    read_join = and_(NotificationRead.event_id == AuditLog.id, NotificationRead.user_id == user.id)
    unread = db.scalar(select(func.count()).select_from(query.outerjoin(NotificationRead, read_join).where(NotificationRead.event_id.is_(None)).subquery()))
    logs = db.scalars(query.order_by(AuditLog.at.desc(), AuditLog.id.desc()).offset(offset).limit(limit)).all()
    read = set(db.scalars(select(NotificationRead.event_id).where(NotificationRead.user_id == user.id, NotificationRead.event_id.in_([log.id for log in logs]))))
    return {"items": [{"id": log.id, "code": objects[log.object_id][0], "message": message(log), "to": objects[log.object_id][1], "at": log.at.replace(tzinfo=timezone.utc).isoformat(), "read": log.id in read} for log in logs], "total": total, "unread": unread}


class ReadCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ids: list[str] = Field(default_factory=list, max_length=100)
    all: bool = False


@router.post("/read", status_code=204)
def mark_read(cmd: ReadCommand, db: Session = Depends(get_db), user: User = Depends(current_user)):
    query = events_query(visible_objects(db, user), user)
    if not cmd.all:
        if not cmd.ids:
            raise HTTPException(422, "Chọn thông báo cần đánh dấu")
        query = query.where(AuditLog.id.in_(cmd.ids))
    ids = list(db.scalars(query.with_only_columns(AuditLog.id)))
    if not cmd.all and set(ids) != set(cmd.ids):
        raise HTTPException(404, "Thông báo không còn trong phạm vi truy cập")
    if ids:
        # Both supported databases handle duplicate clicks/concurrent tabs atomically.
        if db.bind.dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import insert
        else:
            from sqlalchemy.dialects.sqlite import insert
        for offset in range(0, len(ids), 500):
            db.execute(insert(NotificationRead).values([{"user_id": user.id, "event_id": event_id} for event_id in ids[offset:offset + 500]]).on_conflict_do_nothing(index_elements=["user_id", "event_id"]))
        db.commit()
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
