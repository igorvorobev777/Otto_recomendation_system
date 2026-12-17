import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

import asyncpg
import structlog
from fastapi import FastAPI, Request, Response

from app.api.healthz import router as healthz_router
from app.api.v1.router import api_v1_router
from app.config import settings
from app.logger import setup_logging

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging(log_level=settings.log_level, json_logs=settings.log_json)
    logger.info(
        "application_starting",
        version=settings.app_version,
    )

    try:
        app.state.db_pool = await asyncpg.create_pool(
            dsn=settings.postgres_dsn,
            min_size=1,
            max_size=10,
            command_timeout=settings.db_connect_timeout,
            timeout=settings.db_connect_timeout,
        )
        logger.info("database_pool_created")
    except Exception as exc:
        app.state.db_pool = None
        logger.error("database_pool_init_failed", error=str(exc))

    yield

    if getattr(app.state, "db_pool", None) is not None:
        await app.state.db_pool.close()
        logger.info("database_pool_closed")
    logger.info("application_stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def logging_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )

        start_time = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        response.headers["X-Request-ID"] = request_id
        logger.info(
            "http_request_completed",
            status_code=response.status_code,
            duration_ms=duration_ms,
        )
        return response

    app.include_router(healthz_router)
    app.include_router(api_v1_router)
    return app


app = create_app()
