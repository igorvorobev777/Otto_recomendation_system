from fastapi import APIRouter

from app.config import settings
from app.schemas import VersionResponse

router = APIRouter(tags=["System v1"])


@router.get("/version", response_model=VersionResponse)
async def get_version() -> VersionResponse:
    return VersionResponse(
        name=settings.app_name,
        version=settings.app_version,
    )
