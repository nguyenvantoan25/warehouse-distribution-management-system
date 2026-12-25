"""Scoped bulk fingerprints. No business DTO construction or secret columns."""
import hashlib
import json

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, or_

from app.core.warehouse import central_warehouse_id, warehouse_name
from app.modules.auth.access import ROLE_ACCESS
from app.modules.auth.models import User
from app.modules.catalog import router as catalog
from app.modules.catalog.models import StorageLocation, PartnerMembership, Organization, Sku
from app.modules.catalog.service import memberships
from app.modules.dispatch.models import PickupTask, Package
from app.modules.handover.models import PackageScan, HandoverConfirmation, Receipt
from app.modules.inbound import service as inbound
from app.modules.inbound.models import InboundRequest, InboundLine
from app.modules.outbound import service as outbound
from app.modules.outbound.models import OutboundRequest, OutboundLine, OutboundTask, OutboundAllocation
from app.modules.inventory.models import Warehouse, InventoryBalance, BalanceLocation, InventoryPosting, InboundPosting
from app.modules.inventory.carton_models import Carton


def digest(value):
    return hashlib.sha256(json.dumps(jsonable_encoder(value), sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def rows(db, model, *conditions, columns=None):
    if model is User and columns is None:
        raise ValueError('User fingerprint requires an explicit public column allowlist')
    table = model.__table__
    fields = list(columns) if columns is not None else list(table.columns)
    # Explicit Core rows avoid ORM lazy loads and ensure deterministic ordering.
    return [list(row) for row in db.execute(select(*fields).where(*conditions).order_by(*table.primary_key.columns)).all()]


def visible_revisions(db, user):
    access = ROLE_ACCESS.get(user.role)
    if not access:
        raise HTTPException(403, 'Vai trò không được phép đồng bộ')
    values = {}
    warehouse_id = central_warehouse_id(db)
    linked = memberships(db, user) if user.role in {'SUPPLIER', 'RETAILER_OWNER'} else []
    public_user = [User.id, User.username, User.display_name, User.role, User.active, User.deleted_at, User.version]
    if 'catalog.read' in access:
        values['catalog'] = [catalog.partners(db, user), catalog.skus(db, user),
            catalog.warehouses(db, user), rows(db, StorageLocation, StorageLocation.warehouse_id == warehouse_id),
            catalog.supply_relationships(db, user)]
    if 'inbound.read' in access:
        ids = inbound.scoped(db, user).with_only_columns(InboundRequest.id)
        lines = select(InboundLine.id).where(InboundLine.request_id.in_(ids))
        values['inbound'] = [rows(db, InboundRequest, InboundRequest.id.in_(ids)),
            rows(db, InboundLine, InboundLine.request_id.in_(ids)), rows(db, Carton, Carton.inbound_line_id.in_(lines))]
    if 'outbound.read' in access:
        ids = outbound.scoped(db, user).with_only_columns(OutboundRequest.id)
        lines = select(OutboundLine.id).where(OutboundLine.request_id.in_(ids))
        task_ids = select(OutboundTask.task_id).where(OutboundTask.request_id.in_(ids))
        values['outbound'] = [rows(db, OutboundRequest, OutboundRequest.id.in_(ids)),
            rows(db, OutboundLine, OutboundLine.request_id.in_(ids)),
            rows(db, OutboundAllocation, OutboundAllocation.line_id.in_(lines)),
            rows(db, OutboundTask, OutboundTask.request_id.in_(ids)),
            rows(db, PickupTask, PickupTask.id.in_(task_ids)),
            rows(db, Carton, Carton.outbound_line_id.in_(lines))]
    if 'inventory.read' in access:
        stock_scope = [InventoryBalance.warehouse_id == warehouse_id]
        carton_scope = [Carton.warehouse_id == warehouse_id]
        if user.role == 'RETAILER_OWNER':
            # The availability API also exposes warehouse-owned stock to retailers.
            owners = select(Warehouse.owner_id).where(Warehouse.id == warehouse_id)
            stock_scope.append(or_(InventoryBalance.owner_id.in_(linked), InventoryBalance.owner_id.in_(owners)))
            carton_scope.append(Carton.sku_id.in_(select(Sku.id).where(or_(Sku.owner_id.in_(linked), Sku.owner_id.in_(owners)))))
        balance_ids = select(InventoryBalance.id).where(*stock_scope)
        values['inventory'] = [rows(db, InventoryBalance, *stock_scope),
            rows(db, BalanceLocation, BalanceLocation.balance_id.in_(balance_ids)),
            rows(db, InventoryPosting, InventoryPosting.balance_id.in_(balance_ids)),
            rows(db, InboundPosting, InboundPosting.balance_id.in_(balance_ids)), rows(db, Carton, *carton_scope)]
    if access.intersection({'tasks.read', 'tasks.read.own'}):
        task_filter = PickupTask.shipper_id == user.id if user.role == 'SHIPPER' else PickupTask.warehouse_name == warehouse_name(db)
        task_ids = select(PickupTask.id).where(task_filter)
        request_ids = select(OutboundTask.request_id).where(OutboundTask.task_id.in_(task_ids))
        destination_ids = select(OutboundRequest.owner_id).where(OutboundRequest.id.in_(request_ids))
        shipper_ids = select(PickupTask.shipper_id).where(task_filter)
        values['tasks'] = [rows(db, PickupTask, task_filter), rows(db, Package, Package.task_id.in_(task_ids)),
            rows(db, PackageScan, PackageScan.task_id.in_(task_ids)),
            rows(db, HandoverConfirmation, HandoverConfirmation.task_id.in_(task_ids)),
            rows(db, Receipt, Receipt.task_id.in_(task_ids)), rows(db, OutboundTask, OutboundTask.task_id.in_(task_ids)),
            rows(db, OutboundRequest, OutboundRequest.id.in_(request_ids)),
            rows(db, Organization, Organization.id.in_(destination_ids)),
            rows(db, User, User.id.in_(shipper_ids), columns=public_user)]
    if access.intersection({'dispatch.assign', 'shippers.read'}):
        values['shippers'] = rows(db, User, User.role == 'SHIPPER', User.active.is_(True), columns=public_user)
    if 'accounts.manage' in access:
        values['accounts'] = [rows(db, User, columns=public_user), rows(db, PartnerMembership), rows(db, Organization)]
    return {topic: digest(value) for topic, value in values.items()}
