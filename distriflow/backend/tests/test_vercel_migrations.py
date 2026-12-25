"""Fresh deployment rehearsal in a random schema of the dedicated TEST database only."""
import os
from pathlib import Path
import subprocess
import sys
import uuid
import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


def test_fresh_cloud_schema_migrates_and_bootstraps_without_seed():
    raw=os.getenv('TEST_DATABASE_URL')
    if not raw:
        pytest.skip('Needs dedicated PostgreSQL test database')
    url=make_url(raw)
    assert url.get_backend_name()=='postgresql' and url.database=='distriflow_module_tests'
    schema='vercel_test_'+uuid.uuid4().hex
    engine=create_engine(url,connect_args={'connect_timeout':5})
    try:
        with engine.begin() as c:
            c.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        target=url.update_query_dict({'options':'-csearch_path='+schema})
        env={**os.environ,'DATABASE_URL':target.render_as_string(hide_password=False),'CENTRAL_WAREHOUSE_ID':'','PYTHONIOENCODING':'utf-8'}
        script="""
from app.setup.migrate import upgrade
upgrade()
from app.core.database import SessionLocal
from app.setup.cloud_bootstrap import initialize_empty_database
from app import models
from sqlalchemy import select, func, text
with SessionLocal.begin() as db:
    initialize_empty_database(db,'test-cloud-admin','test-cloud-password-29','Kho test cloud')
with SessionLocal() as db:
    assert db.scalar(text('select version_num from alembic_version')) == '20261213_16'
    assert db.scalar(select(func.count()).select_from(models.User)) == 1
    assert db.scalar(select(func.count()).select_from(models.Warehouse)) == 1
    assert db.scalar(select(func.count()).select_from(models.InventoryBalance)) == 0
    assert db.scalar(select(func.count()).select_from(models.Sku)) == 0
print('fresh-migration-and-bootstrap-ok')
"""
        result=subprocess.run([sys.executable,'-c',script],cwd=Path(__file__).resolve().parents[1],env=env,capture_output=True,text=True,timeout=90)
        assert result.returncode==0, 'Isolated migration/bootstrap failed; no live database was used.'
        assert 'fresh-migration-and-bootstrap-ok' in result.stdout
    finally:
        with engine.begin() as c:
            c.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        engine.dispose()
