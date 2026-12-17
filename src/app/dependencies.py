from typing import cast

import asyncpg
from fastapi import Request


async def get_db_pool(request: Request) -> asyncpg.Pool | None:
    return cast(asyncpg.Pool | None, getattr(request.app.state, "db_pool", None))
