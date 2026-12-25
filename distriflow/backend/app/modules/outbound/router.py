from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session
from app.core.commands import execute
from app.core.database import get_db
from app.modules.auth.access import require_access
from app.modules.auth.models import User
from app.core.schemas import VersionedCommand
from .schemas import OutboundCreate, PackCommand
from . import service
from app.modules.inventory import carton_service
from app.modules.inventory.carton_schemas import CartonScan

router = APIRouter(prefix="/outbound-requests", tags=["outbound"])


@router.get("/{request_id}/cartons")
def cartons(request_id: str, offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=100),
            db: Session = Depends(get_db), user: User = Depends(require_access("outbound.read"))):
    return carton_service.page(db, service.get_request(db, user, request_id), "outbound", offset, limit)


@router.get("/{request_id}/detail")
def detail(request_id: str, db: Session = Depends(get_db), user: User = Depends(require_access("outbound.read"))):
    return service.dto(db, service.get_request(db, user, request_id))


@router.post("/{request_id}/scan-carton")
def scan_carton(request_id: str, cmd: CartonScan,
                key: str | None = Header(default=None, alias="Idempotency-Key"),
                db: Session = Depends(get_db), user: User = Depends(require_access("outbound.manage"))):
    return run(db, user, request_id, key, "outbound.scan-carton", cmd,
               lambda db, request, cmd: carton_service.scan(db, request, cmd, user, "outbound"))


@router.get("")
def requests(
    db: Session = Depends(get_db), user: User = Depends(require_access("outbound.read"))
):
    return [
        service.dto(db, request)
        for request in db.scalars(service.scoped(db, user)).all()
    ]


@router.post("", status_code=201)
def create(
    cmd: OutboundCreate,
    key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    user: User = Depends(require_access("outbound.create")),
):
    return execute(
        db,
        user.id,
        key,
        "outbound.create",
        "outbounds",
        cmd.model_dump(),
        {},
        lambda: service.create(db, user, cmd),
    )


def run(db, user, request_id, key, action, cmd, operation):
    request = service.get_request(db, user, request_id)
    before = service.dto(db, request)

    def apply():
        operation(db, request, cmd)
        db.flush()
        return service.dto(db, request)

    return execute(
        db, user.id, key, action, request.id, cmd.model_dump(), before, apply
    )


@router.post("/{request_id}/approve")
def approve(
    request_id: str,
    cmd: VersionedCommand,
    key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    user: User = Depends(require_access("outbound.manage")),
):
    return run(db, user, request_id, key, "outbound.approve", cmd, service.approve)


@router.post("/{request_id}/pick")
def pick(
    request_id: str,
    cmd: VersionedCommand,
    key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    user: User = Depends(require_access("outbound.manage")),
):
    return run(db, user, request_id, key, "outbound.pick", cmd, service.pick)


@router.post("/{request_id}/pack")
def pack(
    request_id: str,
    cmd: PackCommand,
    key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    user: User = Depends(require_access("outbound.manage")),
):
    return run(db, user, request_id, key, "outbound.pack", cmd, service.pack)


@router.post("/{request_id}/cancel")
def cancel(
    request_id: str,
    cmd: VersionedCommand,
    key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    user: User = Depends(require_access("outbound.cancel")),
):
    return run(db, user, request_id, key, "outbound.cancel", cmd, service.cancel)
