"""Legacy account listing; per-account warehouse assignment has been retired."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.catalog.models import PartnerMembership
from .access import require_access
from .models import User

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("")
def accounts(db: Session = Depends(get_db), actor: User = Depends(require_access("accounts.manage"))):
    users = db.scalars(select(User).where(User.deleted_at.is_(None)).order_by(User.username)).all()
    return [{
        "id": user.id, "username": user.username, "role": user.role,
        "organizationIds": list(db.scalars(select(PartnerMembership.organization_id).where(PartnerMembership.user_id == user.id)).all()),
        "active": user.active,
    } for user in users]


@router.post("/{user_id}/scope", status_code=410)
def retired_scope(user_id: str, actor: User = Depends(require_access("accounts.manage"))):
    raise HTTPException(410, "Đã bỏ gán kho cho tài khoản; hệ thống sử dụng một kho tổng")
