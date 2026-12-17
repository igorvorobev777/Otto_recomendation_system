from unittest.mock import MagicMock

from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.logger import setup_logging
from app.main import create_app


async def test_healthz_ok(client: AsyncClient):
    response = await client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "X-Request-ID" in response.headers


async def test_version_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/version")
    assert response.status_code == 200
    assert response.json() == {
        "name": settings.app_name,
        "version": settings.app_version,
    }


async def test_health_v1_healthy(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    pg = data["components"]["postgres"]
    assert pg["status"] == "up"
    assert "16.4" in pg["version"]
    assert isinstance(pg["response_time_ms"], float)
    assert pg["response_time_ms"] >= 0.0
    assert pg["error"] is None


async def test_health_v1_db_pool_none():
    app = create_app()
    app.state.db_pool = None
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/health")

    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "degraded"
    assert data["components"]["postgres"]["status"] == "down"
    assert data["components"]["postgres"]["error"] == "Database pool is not initialized"


async def test_health_v1_db_exception(mock_db_pool_error: MagicMock):
    app = create_app()
    app.state.db_pool = mock_db_pool_error
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/health")

    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "degraded"
    assert data["components"]["postgres"]["status"] == "down"
    assert data["components"]["postgres"]["error"] == "TimeoutError"


def test_logger_modes():
    setup_logging(log_level="DEBUG", json_logs=True)
    setup_logging(log_level="INFO", json_logs=False)
