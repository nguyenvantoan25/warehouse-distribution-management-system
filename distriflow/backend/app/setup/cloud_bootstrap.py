"""Explicit first administrator/warehouse setup for a NEW cloud test database only."""
import argparse
import getpass
import re
import uuid
from sqlalchemy import func, select, text

from app import models
from app.core.database import Base, SessionLocal, engine
from app.modules.auth.access import password_hash


def initialize_empty_database(db, username, password, warehouse_name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,63}", username):
        raise ValueError("Username must have 3-64 letters/digits/dots/underscores/hyphens.")
    if not 12 <= len(password) <= 128:
        raise ValueError("Password must have 12-128 characters.")
    if not warehouse_name.strip() or len(warehouse_name.strip()) > 160:
        raise ValueError("Warehouse name must have 1-160 characters.")
    if db.get_bind().dialect.name == 'postgresql':
        db.execute(text('SELECT pg_advisory_xact_lock(918309316)'))
    # Refuse any existing application data, not just an existing username.
    for table in Base.metadata.sorted_tables:
        if db.scalar(select(func.count()).select_from(table)):
            raise ValueError("Database is not empty. No accounts or business data were changed.")
    owner = models.Organization(id=str(uuid.uuid4()), name=warehouse_name.strip(), kind="WAREHOUSE")
    db.add(owner)
    db.flush()
    db.add_all([
        models.Warehouse(id=str(uuid.uuid4()), name=warehouse_name.strip(), owner_id=owner.id),
        models.User(id=str(uuid.uuid4()), username=username, display_name=username,
                    password_hash=password_hash(password), role="WAREHOUSE_ADMIN", active=True),
    ])
    db.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-empty-database', action='store_true', required=True)
    parser.add_argument('--username', default='admin-test')
    parser.add_argument('--warehouse-name', default='Kho kiểm thử')
    args = parser.parse_args()
    if engine.dialect.name != 'postgresql':
        raise SystemExit('This setup requires a dedicated PostgreSQL database.')
    password = getpass.getpass('New admin password (12-128 characters, hidden): ')
    if password != getpass.getpass('Repeat new password (hidden): '):
        raise SystemExit('Passwords do not match. Nothing was changed.')
    try:
        with SessionLocal.begin() as db:
            initialize_empty_database(db, args.username, password, args.warehouse_name)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    print('Created one administrator and one warehouse. No sample inventory or orders were added.')


if __name__ == '__main__':
    main()
