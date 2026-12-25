"""Session creation and public profile; passwords never enter API DTOs."""

import secrets
from datetime import timedelta
from sqlalchemy import select
from fastapi import HTTPException
from app.core.commands import utcnow
from .models import User, AccessSession
from .access import ROLE_ACCESS, token_hash, verify_password


def profile(user: User, session: AccessSession):
    from sqlalchemy.orm import object_session
    from .avatar import profile_avatar
    db = object_session(user)
    return {
        "id": user.id,
        "username": user.username,
        "displayName": user.display_name or user.username,
        "avatarUrl": profile_avatar(db, user.id) if db and session.purpose == "web" else None,
        "role": user.role,
        "access": sorted(ROLE_ACCESS.get(user.role, set()).intersection({"inbound.scan"})) if session.purpose == "inbound-scanner" else sorted(ROLE_ACCESS.get(user.role, set())),
        "sessionPurpose": session.purpose,
        "csrfToken": session.csrf_token,
    }


def open_session(db, command, required_role=None, purpose="web"):
    user = db.scalar(select(User).where(User.username == command.username))
    if (
        not user
        or not user.active
        or user.deleted_at is not None
        or not verify_password(command.password, user.password_hash)
    ):
        raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng")
    if required_role and user.role != required_role:
        raise HTTPException(403, "Tài khoản không được phép đăng nhập ứng dụng này")
    token = secrets.token_urlsafe(48)
    session = AccessSession(
        token_hash=token_hash(token),
        user_id=user.id,
        csrf_token=secrets.token_urlsafe(32),
        purpose=purpose,
        expires_at=utcnow() + timedelta(hours=8),
    )
    db.add(session)
    db.commit()
    return user, session, token
