"""Explicit, additive synthetic business dataset. Never invoked during startup."""
import argparse
import json
import secrets
from dataclasses import asdict, dataclass

from sqlalchemy import func, select
from app.core.commands import AuditLog, execute
from app.core.database import SessionLocal
from app.core.schemas import VersionedCommand
from app.core.warehouse import central_warehouse_id
from app.modules.auth.models import User
from app.modules.catalog.models import Organization, PartnerMembership, Sku
from app.modules.catalog.schemas import SupplyCodeCreate
from app.modules.catalog.service import create_supply_by_code
from app.modules.directory import service as directory
from app.modules.directory.schemas import CreateAccount
from app.modules.inbound import service as inbound
from app.modules.inbound.models import InboundRequest, InboundLine
from app.modules.inbound.schemas import SupplierInboundCreate, ReviewCommand, ReceiveCommand, PutawayCommand
from app.modules.outbound import service as outbound
from app.modules.outbound.models import OutboundRequest, OutboundTask
from app.modules.outbound.schemas import OutboundCreate, PackCommand
from app.modules.inventory.models import Warehouse
from app.modules.inventory import carton_service
from app.modules.inventory.carton_models import Carton
from app.modules.inventory.carton_schemas import CartonScan
from app.modules.inventory.rack_service import initialize_racks
from app.modules.inventory.rack_schemas import RackInitializeCommand
from app.modules.dispatch import service as dispatch
from app.modules.dispatch.models import PickupTask, Package
from app.modules.dispatch.schemas import AssignCommand, RespondCommand
from app.modules.handover import service as handover
from app.modules.handover.schemas import ScanCommand
from app.modules.delivery.service import transition

BATCH = 'synthetic-load-20261212-v1'
ACTOR = 'synthetic-load-test'
NOTE = 'DỮ LIỆU ẢO KIỂM THỬ — quét và giao nhận được mô phỏng, không phải giao dịch thực tế. ' + BATCH


@dataclass(frozen=True)
class Plan:
    products: int = 120
    accounts_per_role: int = 20
    cartons_per_product: int = 12
    extra_inbounds: int = 60
    outbounds: int = 120


def audit(db, action, obj, before=None):
    db.flush()
    after = {'id': obj.id, 'sample': True, 'batch': BATCH, 'simulation': True}
    for field in ('code', 'status', 'version'):
        if hasattr(obj, field):
            after[field] = getattr(obj, field)
    db.add(AuditLog(actor_id=ACTOR, object_id=obj.id, action=action, before=before or {}, after=after))
    db.flush()


def step(db, action, obj, call):
    before = {'status': obj.status, 'version': obj.version}
    call()
    audit(db, action, obj, before)


def linked_org(db, user, kind):
    orgs = db.scalars(select(Organization).join(PartnerMembership, PartnerMembership.organization_id == Organization.id)
                      .where(PartnerMembership.user_id == user.id)).all()
    if len(orgs) != 1 or orgs[0].kind != kind or not orgs[0].active:
        raise ValueError('Tài khoản chính phải liên kết đúng một đối tác hoạt động, không tự sửa liên kết cũ')
    return orgs[0]


def install(db, admin_name, supplier_name, retailer_name, shipper_name, plan=Plan(), progress=lambda _: None):
    if plan.products < 10 or plan.accounts_per_role < 1 or plan.cartons_per_product < 12:
        raise ValueError('Kế hoạch cần ít nhất 10 SKU, 1 tài khoản/role và 12 Thùng/SKU')
    actors = []
    for name, role in zip([admin_name, supplier_name, retailer_name, shipper_name],
                          ['WAREHOUSE_ADMIN', 'SUPPLIER', 'RETAILER_OWNER', 'SHIPPER']):
        user = db.scalar(select(User).where(User.username == name, User.role == role, User.active.is_(True), User.deleted_at.is_(None)))
        if not user:
            raise ValueError('Thiếu tài khoản chính hoạt động đúng role; chưa thêm dữ liệu')
        actors.append(user)
    admin, supplier, retailer, shipper = actors
    supplier_org = linked_org(db, supplier, 'SUPPLIER')
    linked_org(db, retailer, 'RETAILER')
    target = db.scalar(select(Warehouse).where(Warehouse.id == central_warehouse_id(db)).with_for_update())
    if not target or not target.owner_id:
        raise ValueError('Kho tổng cần có tổ chức chủ kho, không tự tạo hoặc đổi cấu hình kho')
    payload = {'batch': BATCH, 'plan': asdict(plan), 'actors': [u.id for u in actors], 'warehouseId': target.id}

    def apply():
        if db.scalar(select(Sku.id).where(Sku.code.like('TEST-V1-%')).limit(1)) or db.scalar(select(User.id).where(User.username.like('test.v1.%')).limit(1)):
            raise ValueError('Tiền tố TEST-V1/test.v1 đã tồn tại nhưng không có receipt phù hợp; không ghi đè')
        # Preserve complete original business rows, including credential fields in memory only.
        # Never log or serialize them. An accidental update aborts before the batch commits.
        from app.core.database import Base
        protected = {}
        for name in ('users', 'organizations', 'partner_memberships', 'skus', 'supply_relationships',
                     'warehouses', 'storage_locations', 'inventory_balances', 'balance_locations',
                     'inbound_requests', 'inbound_lines', 'inbound_postings', 'outbound_requests',
                     'outbound_lines', 'outbound_allocations', 'outbound_tasks', 'pickup_tasks',
                     'packages', 'package_items', 'package_scans', 'handover_confirmations',
                     'handover_receipts', 'stock_reservations', 'inventory_postings', 'cartons',
                     'sku_locations', 'stock_movements'):
            table = Base.metadata.tables.get(name)
            if table is not None:
                keys = list(table.primary_key.columns)
                protected[name] = (table, keys, {tuple(row[k.name] for k in keys): dict(row) for row in db.execute(select(table)).mappings()})
        initialize_racks(db, admin, RackInitializeCommand(warehouse_id=target.id, total_positions=10000))
        progress('Đang tạo tài khoản và danh mục test')
        groups = {}
        for role, key, label in [('SUPPLIER', 'supplier', 'Nhà cung cấp'), ('RETAILER_OWNER', 'retailer', 'Đại lý'), ('SHIPPER', 'shipper', 'Shipper')]:
            groups[key] = []
            for i in range(plan.accounts_per_role):
                result = directory.create(db, admin, CreateAccount(
                    username=f'test.v1.{key}.{i+1:03}', name=f'[TEST] {label} {i+1:03}', role=role,
                    password=secrets.token_urlsafe(24), supplied_goods='Hàng tổng hợp kiểm thử: đồ uống, thực phẩm, gia dụng' if role == 'SUPPLIER' else None))
                user = db.get(User, result['id'])
                groups[key].append(user)
                audit(db, 'directory.create', user)
        categories = ['Nước uống đóng chai', 'Sữa hộp', 'Dầu ăn', 'Cà phê', 'Bánh quy', 'Nước giặt',
                      'Nước giải khát', 'Mì ăn liền', 'Gia vị', 'Khăn giấy', 'Ngũ cốc', 'Nước rửa chén']
        product_ids = []
        suppliers = []
        for i in range(plan.products):
            name = f'[TEST] {categories[i % len(categories)]} – Quy cách {i // len(categories) + 1:02}'
            body = dict(sku_code=f'TEST-V1-{i+1:04}', product_name=name, storage_grade=5 - i % 5)
            result = create_supply_by_code(db, SupplyCodeCreate(supplier_id=supplier_org.id, **body), admin)
            other = groups['supplier'][i % plan.accounts_per_role]
            create_supply_by_code(db, SupplyCodeCreate(supplier_id=linked_org(db, other, 'SUPPLIER').id, **body), admin)
            product_ids.append(result['sku_id'])
            suppliers.append(supplier if i % 2 == 0 else other)
        db.flush()

        def make_inbound(index, user, lines):
            result = inbound.create_from_supplier(db, user, SupplierInboundCreate(lines=lines))
            doc = db.get(InboundRequest, result['id'])
            doc.code = f'NK-TEST-V1-{index+1:04}'
            doc.note = NOTE
            audit(db, 'inbound.supplier-submit', doc)
            return doc

        def review(doc, accepted=True):
            step(db, 'inbound.review', doc, lambda: inbound.review(db, doc, ReviewCommand(version=doc.version, accepted=accepted, note=NOTE)))

        def scan_receipt(doc, partial=False, quarantine=False):
            values = db.scalars(carton_service.document_cartons(doc, 'inbound').order_by(Carton.code)).all()
            for index, carton in enumerate(values[:max(1, len(values)//2)] if partial else values):
                carton_service.scan(db, doc, CartonScan(version=doc.version, code=carton.code,
                    condition='quarantined' if quarantine and index == 0 else 'good'), admin, 'inbound')
                audit(db, 'inbound.scan-carton', doc)

        def receive(doc):
            lines = db.scalars(select(InboundLine).where(InboundLine.request_id == doc.id)).all()
            body = []
            for line in lines:
                counts = carton_service.inbound_counts(db, line)
                body.append(dict(line_id=line.id, good=counts.get('received', 0), quarantined=counts.get('quarantined', 0)))
            step(db, 'inbound.receive', doc, lambda: inbound.receive(db, doc, ReceiveCommand(version=doc.version, lines=body, note=NOTE)))

        for i, sku in enumerate(product_ids):
            doc = make_inbound(i, suppliers[i], [{'sku_id': sku, 'quantity': plan.cartons_per_product}])
            review(doc); scan_receipt(doc, quarantine=i % 10 == 0); receive(doc)
            step(db, 'inbound.putaway', doc, lambda: inbound.putaway(db, doc, PutawayCommand(version=doc.version)))
            if i % 20 == 0:
                progress(f'Đã nhập mô phỏng {i+1}/{plan.products} SKU')
        for i in range(plan.extra_inbounds):
            doc = make_inbound(plan.products + i, supplier, [{'sku_id': product_ids[(i+j) % plan.products], 'quantity': 2} for j in range(3)])
            stage = i % 6
            if stage == 0:
                continue
            review(doc, accepted=stage != 1)
            if stage in (1, 2):
                continue
            scan_receipt(doc, partial=stage == 3)
            if stage == 5:
                receive(doc)

        progress('Đang tạo phiếu xuất, phân công và giao nhận mô phỏng')
        for i in range(plan.outbounds):
            dealer = retailer if i % 3 != 2 else groups['retailer'][(i // 3) % plan.accounts_per_role]
            result = outbound.create(db, dealer, OutboundCreate(owner_id=linked_org(db, dealer, 'RETAILER').id,
                warehouse_id=target.id, lines=[{'sku_id': product_ids[(i+j*3) % plan.products], 'quantity': 1} for j in range(3)]))
            doc = db.get(OutboundRequest, result['id'])
            doc.code = f'XK-TEST-V1-{i+1:04}'
            audit(db, 'outbound.create', doc)
            stage = i % 14
            if stage == 0:
                continue
            if stage == 1:
                step(db, 'outbound.cancel', doc, lambda: outbound.cancel(db, doc, VersionedCommand(version=doc.version)))
                continue
            step(db, 'outbound.approve', doc, lambda: outbound.approve(db, doc, VersionedCommand(version=doc.version)))
            if stage == 2:
                continue
            for carton in db.scalars(carton_service.document_cartons(doc, 'outbound')).all():
                carton_service.scan(db, doc, CartonScan(version=doc.version, code=carton.code), admin, 'outbound')
                audit(db, 'outbound.scan-carton', doc)
            step(db, 'outbound.pick', doc, lambda: outbound.pick(db, doc, VersionedCommand(version=doc.version)))
            if stage == 3:
                continue
            step(db, 'outbound.pack', doc, lambda: outbound.pack(db, doc, PackCommand(version=doc.version, package_count=3)))
            task = db.get(PickupTask, db.get(OutboundTask, doc.id).task_id)
            if stage == 4:
                continue
            driver = shipper if i % 3 != 2 else groups['shipper'][(i // 3) % plan.accounts_per_role]
            step(db, 'assign', task, lambda: dispatch.assign(db, admin, task, AssignCommand(version=task.version, shipper_id=driver.id)))
            if stage == 5:
                continue
            step(db, 'respond', task, lambda: dispatch.respond(task, RespondCommand(version=task.version, accepted=True)))
            if stage == 6:
                continue
            step(db, 'arrive', task, lambda: dispatch.arrive(task, VersionedCommand(version=task.version)))
            if stage == 7:
                continue
            for package in db.scalars(select(Package).where(Package.task_id == task.id)).all():
                step(db, 'scan', task, lambda: handover.scan(db, task, ScanCommand(version=task.version, package_code=package.code)))
            step(db, 'shipper-confirm', task, lambda: handover.shipper_confirm(db, driver, task, VersionedCommand(version=task.version)))
            if stage == 8:
                continue
            step(db, 'warehouse-confirm', task, lambda: handover.warehouse_confirm(db, admin, task, VersionedCommand(version=task.version)))
            if stage == 9:
                continue
            step(db, 'delivery.destination-arrive', task, lambda: transition(db, driver, task, doc, VersionedCommand(version=task.version), 'destination-arrive'))
            if stage == 10:
                continue
            step(db, 'delivery.delivery-confirm', task, lambda: transition(db, driver, task, doc, VersionedCommand(version=task.version), 'delivery-confirm'))
            if stage == 11:
                continue
            step(db, 'delivery.confirm-receipt', doc, lambda: transition(db, dealer, task, doc, VersionedCommand(version=doc.version), 'confirm-receipt', task_version=False))
        db.flush()
        for table, keys, old in protected.values():
            current = {tuple(row[k.name] for k in keys): dict(row) for row in db.execute(select(table)).mappings()}
            if any(current.get(key) != value for key, value in old.items()):
                raise ValueError('Phát hiện thay đổi dữ liệu cũ; rollback toàn bộ dữ liệu test')
        sample_skus = select(Sku.id).where(Sku.code.like('TEST-V1-%'))
        counts = dict(db.execute(select(Carton.state, func.count()).where(Carton.sku_id.in_(sample_skus)).group_by(Carton.state)).all())
        return {'id': BATCH + ':' + target.id, 'sample': True, 'simulation': True, 'batch': BATCH, 'plan': asdict(plan),
                'createdAccounts': plan.accounts_per_role * 3, 'cartonStates': counts,
                'inboundStates': dict(db.execute(select(InboundRequest.status, func.count()).where(InboundRequest.code.like('NK-TEST-V1-%')).group_by(InboundRequest.status)).all()),
                'outboundStates': dict(db.execute(select(OutboundRequest.status, func.count()).where(OutboundRequest.code.like('XK-TEST-V1-%')).group_by(OutboundRequest.status)).all()),
                'taskStates': dict(db.execute(select(PickupTask.status, func.count()).where(PickupTask.code.like('BG-TEST-V1-%')).group_by(PickupTask.status)).all()),
                'note': NOTE}

    return execute(db, ACTOR, BATCH + ':' + target.id, 'sample.load.install', target.id, payload, {}, apply)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--confirm-synthetic', action='store_true')
    for role in ('admin', 'supplier', 'retailer', 'shipper'):
        parser.add_argument('--' + role)
    args = parser.parse_args()
    if not args.apply:
        print(json.dumps({'dryRun': True, 'batch': BATCH, 'plan': asdict(Plan()), 'note': NOTE}, ensure_ascii=False, indent=2))
        return
    if not args.confirm_synthetic or not all([args.admin, args.supplier, args.retailer, args.shipper]):
        parser.error('--apply yêu cầu --confirm-synthetic và tên bốn tài khoản chính')
    with SessionLocal() as db:
        result = install(db, args.admin, args.supplier, args.retailer, args.shipper, progress=lambda text: print(text, flush=True))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
