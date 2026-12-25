"""Private self-service avatar storage. Accept bounded RGBA pixels, never image code."""
import base64
import binascii
import hashlib
import struct
import zlib
from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, ForeignKey, LargeBinary, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.commands import execute, utcnow
from app.core.database import Base, get_db
from .access import current_user
from .models import User

SIDE = 256
PIXEL_BYTES = SIDE * SIDE * 4
ENCODED_LENGTH = ((PIXEL_BYTES + 2) // 3) * 4


class UserAvatar(Base):
    __tablename__ = "user_avatars"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    png: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class AvatarCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pixels: str | None = Field(max_length=ENCODED_LENGTH, description="Base64 of exactly 256x256x4 row-major RGBA bytes; null removes the current user's avatar. No image file, URL or SVG is accepted.")


def avatar_url(digest):
    return f"/api/v1/auth/avatar?v={digest}" if digest else None


def profile_avatar(db, user_id):
    return avatar_url(db.scalar(select(UserAvatar.digest).where(UserAvatar.user_id == user_id)))


def make_png(encoded: str) -> bytes:
    if len(encoded) != ENCODED_LENGTH:
        raise HTTPException(422, "Ảnh đại diện phải có kích thước 256 × 256")
    try:
        pixels = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, "Dữ liệu ảnh đại diện không hợp lệ")
    if len(pixels) != PIXEL_BYTES:
        raise HTTPException(422, "Dữ liệu ảnh đại diện không đúng kích thước")

    def chunk(kind, data):
        return struct.pack("!I", len(data)) + kind + data + struct.pack("!I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    # The server creates only a single-frame PNG: no metadata or user-controlled chunks.
    rows = b"".join(b"\x00" + pixels[y * SIDE * 4:(y + 1) * SIDE * 4] for y in range(SIDE))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack("!2I5B", SIDE, SIDE, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/avatar")
def read_avatar(user: User = Depends(current_user), db: Session = Depends(get_db)):
    avatar = db.get(UserAvatar, user.id)
    if not avatar:
        raise HTTPException(404, "Chưa có ảnh đại diện")
    return Response(avatar.png, media_type="image/png", headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    })


@router.post("/avatar")
def save_avatar(command: AvatarCommand, user: User = Depends(current_user),
                db: Session = Depends(get_db), idempotency_key: str | None = Header(None)):
    png = make_png(command.pixels) if command.pixels is not None else None
    digest = hashlib.sha256(png).hexdigest() if png else None
    # Serialize changes to a user's own image; never update account credentials/version.
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    before = {"avatarUrl": profile_avatar(db, user.id)}

    def operation():
        row = db.get(UserAvatar, user.id)
        if png is None:
            if row:
                db.delete(row)
        elif row:
            row.png, row.digest, row.updated_at = png, digest, utcnow()
        else:
            db.add(UserAvatar(user_id=user.id, png=png, digest=digest))
        return {"id": user.id, "avatarUrl": avatar_url(digest)}

    return execute(db, user.id, idempotency_key, "profile.avatar", user.id,
                   {"digest": digest}, before, operation)
