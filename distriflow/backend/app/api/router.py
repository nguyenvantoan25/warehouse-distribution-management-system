"""Domain routers keep their own access, warehouse and organization checks."""

from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.auth.avatar import router as avatar_router
from app.modules.auth.scopes import router as account_scopes_router
from app.modules.catalog.router import router as catalog_router
from app.modules.catalog.location_management import router as location_management_router
from app.modules.dispatch.router import router as dispatch_router
from app.modules.delivery.router import router as delivery_router
from app.modules.handover.router import router as handover_router
from app.modules.inbound.router import router as inbound_router
from app.modules.inbound.scanner_router import router as inbound_scanner_router
from app.modules.inventory.router import router as inventory_router
from app.modules.inventory.rack_router import router as rack_router
from app.modules.directory.router import router as directory_router
from app.modules.outbound.router import router as outbound_router
from app.modules.platform.router import router as platform_router
from app.modules.platform.realtime import router as realtime_router
from app.modules.platform.notifications import router as notifications_router

router = APIRouter(prefix="/api/v1")
for domain_router in (
    auth_router,
    avatar_router,
    account_scopes_router,
    directory_router,
    platform_router,
    realtime_router,
    notifications_router,
    dispatch_router,
    delivery_router,
    inventory_router,
    rack_router,
    catalog_router,
    location_management_router,
    inbound_router,
    inbound_scanner_router,
    outbound_router,
    handover_router,
):
    router.include_router(domain_router)
