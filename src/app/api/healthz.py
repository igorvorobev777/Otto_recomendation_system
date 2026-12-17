from fastapi import APIRouter

from app.schemas import LivenessResponse

router = APIRouter(tags=["Infrastructure"])


@router.get("/healthz", response_model=LivenessResponse)
async def healthz() -> LivenessResponse:
    return LivenessResponse(status="ok")
