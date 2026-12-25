"""System-wide warehouse, never a stored attribute of an account."""
import os
from fastapi import HTTPException
from sqlalchemy import select


def central_warehouse(db, required=True):
    from app.modules.inventory.models import Warehouse

    configured = os.getenv("CENTRAL_WAREHOUSE_ID", "").strip()
    if configured:
        warehouse = db.get(Warehouse, configured)
        if warehouse is None:
            raise HTTPException(503, "Kho tổng cấu hình không tồn tại; cần kiểm tra hệ thống")
        if len(db.scalars(select(Warehouse.id).where(Warehouse.name == warehouse.name).limit(2)).all()) != 1:
            raise HTTPException(503, "Tên kho bị trùng; cần đối chiếu lịch sử trước khi vận hành")
        return warehouse
    records = db.scalars(select(Warehouse).limit(2)).all()
    if len(records) > 1:
        raise HTTPException(503, "Có nhiều kho; cần cấu hình CENTRAL_WAREHOUSE_ID ở cấp hệ thống")
    if not records:
        if required:
            raise HTTPException(503, "Chưa có kho tổng; cần kiểm tra cấu hình hệ thống")
        return None
    return records[0]


def warehouse_name(db):
    warehouse = central_warehouse(db, required=False)
    return warehouse.name if warehouse else ""


def central_warehouse_id(db):
    warehouse = central_warehouse(db, required=False)
    return warehouse.id if warehouse else ""
