"""Import only verified local credentials; never changes authentication hashes."""
import json
from pathlib import Path
from sqlalchemy import select
from app.core.config import BACKEND_DIR
from app.core.database import SessionLocal
from app.core.commands import AuditLog
from app.modules.auth.access import verify_password
from app.modules.auth.models import User
from app.modules.directory.passwords import cipher, encrypt


def import_verified(db, rows):
    if cipher() is None:
        raise RuntimeError("Configure ACCOUNT_PASSWORD_KEY before importing")
    imported = 0
    for row in rows:
        user = db.scalar(select(User).where(
            User.username == row.get("username"), User.active.is_(True),
            User.deleted_at.is_(None), User.role.in_(["SHIPPER", "SUPPLIER", "RETAILER_OWNER"]),
        ).with_for_update())
        password = row.get("password")
        if not user or user.password_ciphertext or not isinstance(password, str):
            continue
        if not verify_password(password, user.password_hash):
            continue
        user.password_ciphertext = encrypt(user.id, password)
        db.add(AuditLog(actor_id="setup:verified-local-credentials", object_id=user.id,
                        action="directory.password.import_verified", before={}, after={"imported": True}))
        imported += 1
    db.commit()
    return imported


def main():
    rows = json.loads((BACKEND_DIR / "accounts.local.json").read_text(encoding="utf-8-sig"))
    with SessionLocal() as db:
        count = import_verified(db, rows)
    print(f"Imported {count} verified managed credentials. Login passwords unchanged.")


if __name__ == "__main__":
    main()
