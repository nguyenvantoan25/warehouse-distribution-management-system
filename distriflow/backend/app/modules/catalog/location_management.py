"""Operational location configuration, intentionally independent of inventory projections."""
from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.commands import execute
from app.core.schemas import VersionedCommand
from app.core.warehouse import central_warehouse_id
from app.modules.auth.access import require_access
from app.modules.auth.models import User
from app.modules.inventory.models import Warehouse
from app.modules.inventory.rack_service import LAYOUT
from .models import StorageLocation

router = APIRouter(prefix='/locations', tags=['catalog'])


class ManagedLocationDto(BaseModel):
    id: str
    code: str
    warehouseId: str
    layoutVersion: int
    row: int | None
    level: int | None
    column: int | None
    isBlocked: bool
    version: int


class ManagementLayoutDto(BaseModel):
    rows: int
    levels: int
    columns: int
    rackType: Literal['single']
    totalPositions: int
    capacityPerPosition: int
    version: int


class LocationConfigurationDto(BaseModel):
    warehouseId: str
    layout: ManagementLayoutDto
    locations: list[ManagedLocationDto]


class AvailabilityResult(ManagedLocationDto):
    reason: str


def dto(location):
    return {'id': location.id, 'code': location.code, 'warehouseId': location.warehouse_id,
            'layoutVersion': location.layout_version, 'row': location.rack_row,
            'level': location.rack_level, 'column': location.rack_bay,
            'isBlocked': location.is_blocked, 'version': location.version}


class AvailabilityCommand(VersionedCommand):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    is_blocked: bool = Field(strict=True)
    reason: str = Field(min_length=3, max_length=300)


@router.get('/management', response_model=LocationConfigurationDto)
def management(response: Response, db: Session = Depends(get_db), user: User = Depends(require_access('catalog.manage'))):
    response.headers['Cache-Control'] = 'no-store, private'
    warehouse_id = central_warehouse_id(db)
    if not warehouse_id:
        raise HTTPException(503, 'Chưa có kho tổng; cần kiểm tra cấu hình')
    rows = db.scalars(select(StorageLocation).where(StorageLocation.warehouse_id == warehouse_id)
                      .order_by(StorageLocation.code)).all()
    return {'warehouseId': warehouse_id, 'layout': LAYOUT, 'locations': [dto(row) for row in rows]}


@router.post('/{location_id}/availability', response_model=AvailabilityResult)
def availability(location_id: str, cmd: AvailabilityCommand,
                 key: str | None = Header(default=None, alias='Idempotency-Key'),
                 db: Session = Depends(get_db), user: User = Depends(require_access('catalog.manage'))):
    warehouse_id = central_warehouse_id(db)
    # Same lock order as all putaway writers; prevent selecting an about-to-be-blocked slot.
    db.scalar(select(Warehouse).where(Warehouse.id == warehouse_id).with_for_update())
    location = db.scalar(select(StorageLocation).where(StorageLocation.id == location_id,
                         StorageLocation.warehouse_id == warehouse_id).with_for_update())
    if not location:
        raise HTTPException(404, 'Không tìm thấy vị trí trong kho tổng')
    before = dto(location)

    def apply():
        if location.version != cmd.version:
            raise HTTPException(409, 'Vị trí đã thay đổi; tải lại trước khi khóa/mở')
        if location.is_blocked != cmd.is_blocked:
            location.is_blocked = cmd.is_blocked
            location.version += 1
        db.flush()
        return {**dto(location), 'reason': cmd.reason}

    return execute(db, user.id, key, 'location.availability', location.id, cmd.model_dump(), before, apply)
