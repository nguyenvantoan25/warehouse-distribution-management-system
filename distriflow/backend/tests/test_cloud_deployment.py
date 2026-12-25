import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from app import models
from app.core.database import Base
from app.core.cloud_environment import vercel_environment
from app.modules.auth.access import verify_password
from app.setup.cloud_bootstrap import initialize_empty_database


def environment(**extra):
    return {'VERCEL':'1','DATABASE_URL':'postgresql://test:fake@database.example/test?sslmode=require',
            'COOKIE_SECURE':'true','VERCEL_URL':'deploy-one.vercel.app',**extra}


def test_cloud_urls_are_normalized_and_origins_are_exact():
    result=vercel_environment(environment(VERCEL_PROJECT_PRODUCTION_URL='project.vercel.app',REALTIME_ALLOWED_ORIGINS='https://custom.example'))
    assert result['DATABASE_URL']=='postgresql+psycopg://test:fake@database.example/test?sslmode=require'
    assert set(result['REALTIME_ALLOWED_ORIGINS'].split(','))=={'https://deploy-one.vercel.app','https://project.vercel.app','https://custom.example'}
    assert vercel_environment({})=={}


@pytest.mark.parametrize('url',['','sqlite:///test.db','postgresql://test@localhost/test','postgresql://test@127.0.0.1/test','postgresql://test@db/test','http://database.example/test','postgresql://[invalid'])
def test_cloud_never_silently_uses_local_database(url):
    with pytest.raises(RuntimeError,match='DATABASE_URL'):
        vercel_environment(environment(DATABASE_URL=url))


def test_cloud_requires_secure_cookies_and_explicit_https_origins():
    with pytest.raises(RuntimeError,match='COOKIE_SECURE'):
        vercel_environment(environment(COOKIE_SECURE='false'))
    with pytest.raises(RuntimeError,match='origins'):
        vercel_environment(environment(REALTIME_ALLOWED_ORIGINS='https://*.vercel.app'))


@pytest.mark.parametrize('origin',['https://example.com/path','https://user@example.com','https://example.com?x=1','https://[invalid','http://localhost:5173'])
def test_invalid_origin_forms_are_rejected(origin):
    with pytest.raises(RuntimeError,match='origins'):
        vercel_environment(environment(REALTIME_ALLOWED_ORIGINS=origin))


@pytest.fixture
def empty_db():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def test_explicit_bootstrap_creates_only_one_admin_and_warehouse_and_refuses_rerun(empty_db):
    initialize_empty_database(empty_db,'test-admin','test-only-password-29','Kho test')
    empty_db.commit()
    user=empty_db.scalar(select(models.User))
    assert user.role=='WAREHOUSE_ADMIN' and verify_password('test-only-password-29',user.password_hash)
    warehouse=empty_db.scalar(select(models.Warehouse))
    assert warehouse.name=='Kho test' and warehouse.owner_id is not None
    assert empty_db.scalar(select(func.count()).select_from(models.Sku))==0
    assert empty_db.scalar(select(func.count()).select_from(models.InventoryBalance))==0
    with pytest.raises(ValueError,match='not empty'):
        initialize_empty_database(empty_db,'another-admin','another-password-29','Kho khác')
    assert empty_db.scalar(select(func.count()).select_from(models.User))==1


@pytest.mark.parametrize('username,password,warehouse',[('x','long-test-password','Kho'),('valid','short','Kho'),('valid','long-test-password','')])
def test_invalid_bootstrap_is_non_mutating(empty_db,username,password,warehouse):
    with pytest.raises(ValueError):
        initialize_empty_database(empty_db,username,password,warehouse)
    assert empty_db.scalar(select(func.count()).select_from(models.User))==0
