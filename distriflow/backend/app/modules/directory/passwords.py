"""Optional, explicit password disclosure. Never use command receipts for secrets."""
import json
import os
from datetime import timedelta
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from sqlalchemy import func, select
from app.core.commands import AuditLog, utcnow
from app.modules.auth.access import verify_password
from app.modules.auth.models import User


def cipher():
    key = os.getenv("ACCOUNT_PASSWORD_KEY", "")
    if not key:
        return None
    try:
        return Fernet(key.encode())
    except (ValueError, TypeError):
        raise HTTPException(503, "Cấu hình khóa xem mật khẩu không hợp lệ") from None


def encrypt(user_id, password):
    box = cipher()
    if box is None:
        return None
    value = json.dumps({"userId": user_id, "password": password}).encode()
    return box.encrypt(value).decode()


def decrypt(user):
    box = cipher()
    if box is None:
        raise HTTPException(503, "Chưa cấu hình khóa xem mật khẩu trên máy chủ")
    if not user.password_ciphertext:
        raise HTTPException(409, "Không có bản mật khẩu có thể xem; cần đặt lại mật khẩu một lần")
    try:
        value = json.loads(box.decrypt(user.password_ciphertext.encode()))
        password = value["password"]
        if value["userId"] != user.id or not verify_password(password, user.password_hash):
            raise ValueError()
        return password
    except (InvalidToken, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(409, "Bản mật khẩu lưu không khớp hoặc khóa đã đổi; cần đặt lại mật khẩu") from None


def reveal(db, actor, user_id, cmd):
    from .service import target, check_version

    # Serialize reauthentication attempts per admin across workers; no global RAM counter.
    db.scalar(select(User).where(User.id == actor.id).with_for_update())
    failures = db.scalar(select(func.count(AuditLog.id)).where(
        AuditLog.actor_id == actor.id,
        AuditLog.action == "directory.password.reauth_failed",
        AuditLog.at >= utcnow() - timedelta(minutes=15),
    ))
    if failures >= 5:
        raise HTTPException(429, "Sai xác thực quá nhiều lần; thử lại sau 15 phút")
    if not verify_password(cmd.admin_password.get_secret_value(), actor.password_hash):
        db.add(AuditLog(actor_id=actor.id, object_id=actor.id,
                        action="directory.password.reauth_failed", before={}, after={}))
        db.commit()
        raise HTTPException(403, "Mật khẩu quản trị viên không đúng")
    user = target(db, actor, user_id)
    check_version(user, cmd.version)
    password = decrypt(user)
    # Record only the act of viewing, never plaintext, ciphertext, or a reusable response.
    db.add(AuditLog(actor_id=actor.id, object_id=user.id,
                    action="directory.password.view", before={}, after={"viewed": True}))
    db.commit()
    return {"password": password}
