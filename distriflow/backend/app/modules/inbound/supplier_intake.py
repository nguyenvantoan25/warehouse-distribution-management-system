"""Resolve intake routing from admin configuration, never from supplier input."""
from app.core.warehouse import warehouse_name, central_warehouse_id

from fastapi import HTTPException
from sqlalchemy import select
from app.modules.catalog.models import Organization, Sku, SupplyRelationship
from app.modules.catalog.service import memberships
from app.modules.inventory.models import Warehouse


def configuration(db, user):
    suppliers = db.scalars(
        select(Organization).where(
            Organization.id.in_(memberships(db, user)),
            Organization.kind == "SUPPLIER",
            Organization.active.is_(True),
        )
    ).all()
    if len(suppliers) != 1:
        raise HTTPException(
            422, "Admin cần gắn tài khoản với đúng một nhà cung cấp đang hoạt động"
        )
    supplier = suppliers[0]
    query = (
        select(Warehouse)
        .join(Organization, Organization.id == Warehouse.owner_id)
        .where(
            Organization.active.is_(True),
            Organization.kind == "WAREHOUSE",
            Warehouse.owner_id.in_(
                select(SupplyRelationship.owner_id).where(
                    SupplyRelationship.supplier_id == supplier.id
                )
            ),
        )
    )
    if warehouse_name(db):
        query = query.where(Warehouse.id == central_warehouse_id(db))
    warehouses = db.scalars(query).all()
    if not warehouses:
        raise HTTPException(
            422, "Admin chưa cấu hình kho nhận và mặt hàng cung ứng cho tài khoản này"
        )
    if len(warehouses) != 1:
        raise HTTPException(
            422, "Cấu hình kho tổng không đơn nhất; cần kiểm tra cấu hình hệ thống"
        )
    target = warehouses[0]
    products = db.scalars(
        select(Sku)
        .where(
            Sku.owner_id == target.owner_id,
            Sku.base_unit == "Thùng",
            Sku.id.in_(
                select(SupplyRelationship.sku_id).where(
                    SupplyRelationship.supplier_id == supplier.id,
                    SupplyRelationship.owner_id == target.owner_id,
                )
            ),
        )
        .order_by(Sku.code)
    ).all()
    return supplier, target, products
