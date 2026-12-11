"""Central router aggregator for API v1."""

from fastapi import APIRouter

from app.api.v1 import (
    admin_assignments,
    admin_merchants,
    admin_reports,
    admin_shops,
    admin_stock,
    auth,
    health,
    merchant_customers,
    merchant_distributions,
    merchant_inventory,
    merchant_portal,
    user_portal,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(admin_merchants.router)
api_v1_router.include_router(admin_shops.router)
api_v1_router.include_router(admin_assignments.router)
api_v1_router.include_router(admin_stock.router)
api_v1_router.include_router(admin_reports.router)
api_v1_router.include_router(merchant_portal.router)
api_v1_router.include_router(merchant_inventory.router)
api_v1_router.include_router(merchant_customers.router)
api_v1_router.include_router(merchant_distributions.router)
api_v1_router.include_router(user_portal.router)
