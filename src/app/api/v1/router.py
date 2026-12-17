from fastapi import APIRouter

from app.api.v1 import health, version

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(version.router)
api_v1_router.include_router(health.router)
