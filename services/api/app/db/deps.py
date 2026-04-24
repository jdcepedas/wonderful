from __future__ import annotations

import asyncpg
from fastapi import Request


async def get_pool(request: Request) -> asyncpg.Pool:
    pool = request.app.state.pool
    if pool is None:
        raise RuntimeError("Database pool is not initialized")
    return pool
