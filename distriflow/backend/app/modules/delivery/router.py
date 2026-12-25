from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.schemas import VersionedCommand
from app.modules.auth.access import require_access
from app.modules.auth.models import User
from app.modules.dispatch.schemas import TaskDto
from . import service

router = APIRouter(tags=["delivery"])


@router.post("/pickup-tasks/{task_id}/destination-arrive", response_model=TaskDto)
def arrive(task_id: str, cmd: VersionedCommand,
           key: str | None = Header(default=None, alias="Idempotency-Key"),
           db: Session = Depends(get_db), user: User = Depends(require_access("delivery.update"))):
    return service.shipper_command(db, user, task_id, key, cmd, "destination-arrive")


@router.post("/pickup-tasks/{task_id}/delivery-confirm", response_model=TaskDto)
def deliver(task_id: str, cmd: VersionedCommand,
            key: str | None = Header(default=None, alias="Idempotency-Key"),
            db: Session = Depends(get_db), user: User = Depends(require_access("delivery.update"))):
    return service.shipper_command(db, user, task_id, key, cmd, "delivery-confirm")


@router.post("/outbound-requests/{request_id}/confirm-receipt")
def receive(request_id: str, cmd: VersionedCommand,
            key: str | None = Header(default=None, alias="Idempotency-Key"),
            db: Session = Depends(get_db), user: User = Depends(require_access("delivery.receive"))):
    return service.retailer_command(db, user, request_id, key, cmd)
