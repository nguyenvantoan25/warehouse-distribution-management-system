"""Ordered, audited delivery transitions. Never posts or reverses inventory."""
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select
from app.core.commands import execute
from app.modules.dispatch.models import PickupTask
from app.modules.dispatch.projections import task_dto
from app.modules.dispatch.service import scoped_task
from app.modules.handover.models import Receipt
from app.modules.outbound.models import OutboundRequest, OutboundTask
from app.modules.outbound import service as outbound


def transition(db, user, task, request, cmd, action, task_version=True):
    expected = {"destination-arrive": "handed_over", "delivery-confirm": "destination_arrived", "confirm-receipt": "delivered"}[action]
    version = task.version if task_version else request.version
    if cmd.version != version or task.status != expected or request.status != expected:
        raise HTTPException(409, "Đơn đã thay đổi hoặc chưa đủ bước giao nhận; hãy tải lại")
    if not db.scalar(select(Receipt.id).where(Receipt.task_id == task.id)):
        raise HTTPException(409, "Kho chưa hoàn tất bàn giao và ghi xuất")
    now = datetime.now(timezone.utc)
    if action == "destination-arrive":
        request.destination_arrived_at, request.destination_arrived_by = now, user.id
        status = "destination_arrived"
    elif action == "delivery-confirm":
        if not request.destination_arrived_at:
            raise HTTPException(409, "Shipper chưa xác nhận đến đại lý")
        request.delivered_at, request.delivered_by = now, user.id
        status = "delivered"
    else:
        if not request.delivered_at:
            raise HTTPException(409, "Shipper chưa xác nhận giao hàng")
        request.received_at, request.received_by = now, user.id
        status = "completed"
    task.status = request.status = status
    task.version += 1
    request.version += 1


def shipper_command(db, user, task_id, key, cmd, action):
    # All delivery writes lock task then request, matching warehouse handover.
    task = scoped_task(db, user, task_id, own=True)
    link = db.scalar(select(OutboundTask).where(OutboundTask.task_id == task.id))
    request = db.scalar(select(OutboundRequest).where(OutboundRequest.id == link.request_id).with_for_update()) if link else None
    if not request:
        raise HTTPException(409, "Nhiệm vụ chưa liên kết phiếu xuất và đại lý nhận")
    before = task_dto(db, task).model_dump()

    def apply():
        transition(db, user, task, request, cmd, action)
        db.flush()
        return task_dto(db, task).model_dump()

    return execute(db, user.id, key, "delivery." + action, task.id, cmd.model_dump(), before, apply)


def retailer_command(db, user, request_id, key, cmd):
    # Scope check before acquiring task; no trusted owner/recipient IDs from clients.
    request_id = db.scalar(outbound.scoped(db, user).with_only_columns(OutboundRequest.id).where(OutboundRequest.id == request_id))
    if not request_id:
        raise HTTPException(404, "Không tìm thấy phiếu xuất của đại lý")
    link = db.get(OutboundTask, request_id)
    task = db.scalar(select(PickupTask).where(PickupTask.id == link.task_id).with_for_update()) if link else None
    if not task:
        raise HTTPException(409, "Phiếu xuất chưa được bàn giao")
    request = outbound.get_request(db, user, request_id)
    before = outbound.dto(db, request)

    def apply():
        transition(db, user, task, request, cmd, "confirm-receipt", task_version=False)
        db.flush()
        return outbound.dto(db, request)

    return execute(db, user.id, key, "delivery.confirm-receipt", request.id, cmd.model_dump(), before, apply)
