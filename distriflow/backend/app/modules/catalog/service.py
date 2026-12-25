from app.core.warehouse import central_warehouse_id
from fastapi import HTTPException
from sqlalchemy import select
import uuid
from app.modules.inventory.models import Warehouse
from .models import Organization, PartnerMembership, Sku, SupplyRelationship
from .product_codes import new_product_code


def memberships(db, user):
    return list(
        db.scalars(
            select(PartnerMembership.organization_id).where(
                PartnerMembership.user_id == user.id
            )
        ).all()
    )


def warehouse_owner(db, user, create=False):
    record = db.scalar(
        select(Warehouse)
        .where(Warehouse.id == central_warehouse_id(db))
        .with_for_update()
    )
    if not record:
        raise HTTPException(
            422, "Chưa có kho tổng khả dụng; cần kiểm tra cấu hình hệ thống"
        )
    if not record.owner_id and create:
        owner = Organization(name=record.name, kind="WAREHOUSE")
        db.add(owner)
        db.flush()
        record.owner_id = owner.id
        db.flush()
    return record.owner_id


def warehouse_owner_ids(db, user):
    return select(Warehouse.owner_id).where(
        Warehouse.id == central_warehouse_id(db), Warehouse.owner_id.is_not(None)
    )


def create_supply_by_code(db, cmd, user):
    supplier = db.get(Organization, cmd.supplier_id)
    if not supplier or not supplier.active or supplier.kind != "SUPPLIER":
        raise HTTPException(422, "Nhà cung cấp không hợp lệ hoặc đã ngừng hoạt động")
    if cmd.sku_code is None and cmd.product_name is None:
        raise HTTPException(422, "Nhập tên sản phẩm để cấp mã SKU mới")
    code = cmd.sku_code or new_product_code()
    sku = db.scalar(select(Sku).where(Sku.code == code))
    if cmd.sku_code is None and sku is not None:
        # An unlikely generated-code collision must not link another product.
        raise HTTPException(409, "Không cấp được mã SKU mới; hãy thử lại")
    if cmd.product_name is not None:
        owner_id = warehouse_owner(db, user, create=True)
        if sku and (
            sku.owner_id != owner_id
            or sku.name != cmd.product_name
            or sku.base_unit != "Thùng"
        ):
            raise HTTPException(
                409,
                "Mã SKU đã có thông tin khác hoặc thuộc chủ hàng cũ; không tự ghi đè. Hãy dùng mã đúng hoặc mã mới",
            )
        if not sku:
            if cmd.storage_grade is None:
                raise HTTPException(422, "Chọn cấp lưu kho từ 1 đến 5 cho sản phẩm")
            if cmd.sku_code is None:
                normalized_name = " ".join(cmd.product_name.split()).casefold()
                names = db.scalars(select(Sku.name).where(Sku.owner_id == owner_id))
                if any(" ".join(name.split()).casefold() == normalized_name for name in names):
                    raise HTTPException(
                        409,
                        "Tên sản phẩm đã có trong kho; chọn mã SKU hiện có. Nếu khác quy cách, hãy ghi rõ trong tên sản phẩm",
                    )
            sku = Sku(
                code=code,
                name=cmd.product_name,
                base_unit="Thùng",
                owner_id=owner_id,
                storage_grade=cmd.storage_grade,
            )
            db.add(sku)
            db.flush()
    if not sku:
        raise HTTPException(
            422, "Mã SKU chưa có trong danh mục sản phẩm; hãy khai báo sản phẩm trước"
        )
    owner = db.get(Organization, sku.owner_id)
    if not owner or not owner.active or owner.kind not in {"RETAILER", "WAREHOUSE"}:
        raise HTTPException(
            422, "Chủ hàng của SKU không hợp lệ hoặc đã ngừng hoạt động"
        )
    if owner.kind == "WAREHOUSE" and sku.owner_id != warehouse_owner(db, user):
        raise HTTPException(404, "SKU không thuộc kho quản lý")
    if cmd.storage_grade is not None:
        if sku.storage_grade is not None and sku.storage_grade != cmd.storage_grade:
            raise HTTPException(
                409,
                "SKU đã có cấp lưu kho khác; không tự đổi cấp hoặc di chuyển tồn hiện có",
            )
        sku.storage_grade = cmd.storage_grade
    elif cmd.product_name is not None and sku.storage_grade is None:
        raise HTTPException(422, "Chọn cấp lưu kho từ 1 đến 5 cho sản phẩm")
    relation = db.scalar(
        select(SupplyRelationship).where(
            SupplyRelationship.supplier_id == supplier.id,
            SupplyRelationship.owner_id == sku.owner_id,
            SupplyRelationship.sku_id == sku.id,
        )
    )
    if relation is None:
        relation = SupplyRelationship(
            supplier_id=supplier.id, owner_id=sku.owner_id, sku_id=sku.id
        )
        db.add(relation)
        db.flush()
    return {
        "id": relation.id,
        "supplier_id": relation.supplier_id,
        "owner_id": relation.owner_id,
        "sku_id": relation.sku_id,
        "sku_code": sku.code,
        "storage_grade": sku.storage_grade,
    }


def warehouse(db, user, warehouse_id):
    result = db.get(Warehouse, warehouse_id)
    if not result or result.id != central_warehouse_id(db):
        raise HTTPException(404, "Kho không thuộc phạm vi được cấp")
    return result


def owner_scope(db, user, owner_id):
    owner = db.get(Organization, owner_id)
    if not owner or not owner.active or owner.kind != "RETAILER":
        raise HTTPException(422, "Chủ hàng không hợp lệ")
    if user.role != "WAREHOUSE_ADMIN" and owner_id not in memberships(db, user):
        raise HTTPException(404, "Chủ hàng không thuộc tài khoản của bạn")
    return owner


def supplier_scope(db, user, supplier_id, owner_id, sku_ids):
    supplier = db.get(Organization, supplier_id)
    if not supplier or not supplier.active or supplier.kind != "SUPPLIER":
        raise HTTPException(422, "Nhà cung cấp không hợp lệ")
    if user.role != "WAREHOUSE_ADMIN" and supplier_id not in memberships(db, user):
        raise HTTPException(404, "Nhà cung cấp không thuộc tài khoản của bạn")
    allowed = set(
        db.scalars(
            select(SupplyRelationship.sku_id).where(
                SupplyRelationship.supplier_id == supplier_id,
                SupplyRelationship.owner_id == owner_id,
            )
        ).all()
    )
    if not set(sku_ids).issubset(allowed):
        raise HTTPException(403, "Chưa có quan hệ cung ứng cho SKU và chủ hàng đã chọn")


def validate_lines(db, owner_id, lines, stock_owner_id=None):
    owner = db.get(Organization, owner_id)
    if not owner or not owner.active or owner.kind not in {"RETAILER", "WAREHOUSE"}:
        raise HTTPException(422, "Chủ hàng không hợp lệ hoặc đã ngừng hoạt động")
    if not lines or len({line.sku_id for line in lines}) != len(lines):
        raise HTTPException(422, "Danh sách hàng trống hoặc trùng SKU")
    for line in lines:
        sku = db.get(Sku, line.sku_id)
        if not sku or sku.owner_id not in {owner_id, stock_owner_id}:
            raise HTTPException(422, "SKU không thuộc chủ hàng của chứng từ")


def org_dto(org):
    return {"id": org.id, "name": org.name, "kind": org.kind, "active": org.active}


def sku_dto(sku):
    from .storage_policy import storage_policy

    policy = storage_policy(sku.storage_grade)
    return {
        "id": sku.id,
        "code": sku.code,
        "name": sku.name,
        "baseUnit": sku.base_unit,
        "ownerId": sku.owner_id,
        "storageGrade": sku.storage_grade,
        "storageLevels": policy["levels"] if policy else [],
        "positionCapacity": policy["capacity"] if policy else None,
    }


def create_warehouse(db, user, cmd):
    if db.scalar(select(Warehouse).where(Warehouse.id == central_warehouse_id(db))):
        raise HTTPException(
            409, "Hệ thống đã có kho tổng; không tạo thêm kho"
        )
    record = Warehouse(id=str(uuid.uuid4()), name=cmd.name)
    db.add(record)
    db.flush()
    return {"id": record.id, "name": record.name, "ownerId": record.owner_id}
