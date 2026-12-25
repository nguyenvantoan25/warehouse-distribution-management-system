"""Scan-only API. No document review, receipt, putaway or stock mutation here."""
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.commands import execute
from app.modules.auth.access import require_access
from app.modules.auth.models import User
from app.modules.catalog.models import Sku, Organization
from app.modules.inventory.carton_models import Carton
from app.modules.inventory import carton_service
from app.modules.inventory.carton_schemas import CartonScan
from .models import InboundRequest
from .scanner_schemas import ScanInput, ScanDocument, ScanDocuments, ScanHistory
from . import service

router = APIRouter(prefix="/inbound-scanner", tags=["inbound-scanner"])


def scan_document(db, user, request_id, lock=False):
    query = service.scoped(db, user).where(InboundRequest.id == request_id, InboundRequest.carton_tracking.is_(True))
    document = db.scalar(query.with_for_update() if lock else query)
    if not document:
        raise HTTPException(404, "Không tìm thấy phiếu quét trong kho được cấp")
    return document


def summary(db, doc):
    supplier = db.get(Organization, doc.supplier_id)
    progress = carton_service.progress(db, doc, "inbound")
    return {"id": doc.id, "code": doc.code, "version": doc.version, "status": doc.status,
            "supplierName": supplier.name if supplier else "", "progress": progress,
            "canScan": doc.status == "approved" and progress["scanned"] < progress["total"]}


@router.get("", response_model=ScanDocuments)
def documents(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=50),
              db: Session = Depends(get_db), user: User = Depends(require_access("inbound.scan"))):
    query = service.scoped(db, user).where(InboundRequest.status == "approved", InboundRequest.carton_tracking.is_(True))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(InboundRequest.created_at.desc(), InboundRequest.id).offset(offset).limit(limit)).all()
    return {"items": [summary(db, doc) for doc in rows], "total": total, "offset": offset, "limit": limit}


@router.get("/{request_id}", response_model=ScanDocument)
def detail(request_id: str, db: Session = Depends(get_db), user: User = Depends(require_access("inbound.scan"))):
    return summary(db, scan_document(db, user, request_id))


@router.get("/{request_id}/scans", response_model=ScanHistory)
def scans(request_id: str, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=50),
          db: Session = Depends(get_db), user: User = Depends(require_access("inbound.scan"))):
    doc = scan_document(db, user, request_id)
    query = carton_service.document_cartons(doc, "inbound").where(Carton.inbound_scanned_at.is_not(None))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    cartons = db.scalars(query.order_by(Carton.inbound_scanned_at.desc(), Carton.code).offset(offset).limit(limit)).all()
    skus = {s.id: s for s in db.scalars(select(Sku).where(Sku.id.in_({c.sku_id for c in cartons}))).all()}
    return {"items": [{"code": c.code, "skuCode": skus[c.sku_id].code, "skuName": skus[c.sku_id].name,
                       "scannedAt": c.inbound_scanned_at.isoformat() + "Z"} for c in cartons],
            "total": total, "offset": offset, "limit": limit}


@router.post("/{request_id}/scan", response_model=ScanDocument)
def scan(request_id: str, cmd: ScanInput, key: str | None = Header(None, alias="Idempotency-Key"),
         db: Session = Depends(get_db), user: User = Depends(require_access("inbound.scan"))):
    doc = scan_document(db, user, request_id, lock=True)
    before = summary(db, doc)

    def apply():
        carton_service.scan(db, doc, CartonScan(version=cmd.version, code=cmd.code), user, "inbound")
        return summary(db, doc)

    return execute(db, user.id, key, "inbound.scanner-scan", doc.id, cmd.model_dump(), before, apply)
