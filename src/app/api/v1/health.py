import time
from typing import Annotated

import asyncpg
import structlog
from fastapi import APIRouter, Depends, Response, status

from app.dependencies import get_db_pool
from app.schemas import ComponentHealth, HealthCheckResponse

router = APIRouter(tags=["System v1"])
logger = structlog.get_logger(__name__)


async def check_postgres(pool: asyncpg.Pool | None) -> ComponentHealth:
    start_time = time.perf_counter()
    if pool is None:
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return ComponentHealth(
            status="down",
            response_time_ms=latency_ms,
            error="Database pool is not initialized",
        )

    try:
        async with pool.acquire() as conn:
            pg_version = await conn.fetchval("SHOW server_version;")
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return ComponentHealth(
            status="up",
            version=str(pg_version),
            response_time_ms=latency_ms,
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        logger.warning("postgres_healthcheck_failed", error=str(exc), latency_ms=latency_ms)
        return ComponentHealth(
            status="down",
            response_time_ms=latency_ms,
            error=exc.__class__.__name__,
        )


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthCheckResponse}},
)
async def end_to_end_health(
    response: Response,
    db_pool: Annotated[asyncpg.Pool | None, Depends(get_db_pool)],
) -> HealthCheckResponse:
    pg_health = await check_postgres(db_pool)

    components = {"postgres": pg_health}
    is_healthy = all(comp.status == "up" for comp in components.values())

    if not is_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthCheckResponse(
        status="healthy" if is_healthy else "degraded",
        components=components,
    )
