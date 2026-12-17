from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


@pytest.fixture
def mock_db_pool_up() -> MagicMock:
    conn = AsyncMock()
    conn.fetchval.return_value = "16.4 (Debian 16.4-1.pgdg120+1)"

    acquire_cm = AsyncMock()
    acquire_cm.__aenter__.return_value = conn
    acquire_cm.__aexit__.return_value = None

    pool = MagicMock()
    pool.acquire.return_value = acquire_cm
    return pool


@pytest.fixture
def mock_db_pool_error() -> MagicMock:
    acquire_cm = AsyncMock()
    acquire_cm.__aenter__.side_effect = TimeoutError("DB connection timed out")

    pool = MagicMock()
    pool.acquire.return_value = acquire_cm
    return pool


@pytest.fixture
def client(mock_db_pool_up: MagicMock) -> AsyncClient:
    app = create_app()
    app.state.db_pool = mock_db_pool_up
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")
