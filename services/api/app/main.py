from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import Lifespan

from app.config import get_settings
from app.db import pool as db_pool
from app.routers import health
from app.routers.v1 import chat as v1_chat
from app.routers.v1 import meta as v1_meta
from app.routers.v1 import providers as v1_providers


@asynccontextmanager
async def default_lifespan(app: FastAPI):
    settings = get_settings()
    pool = await db_pool.create_pool(settings)
    app.state.pool = pool
    try:
        yield
    finally:
        await db_pool.close_pool(pool)
        app.state.pool = None


def create_app(
    *,
    lifespan: Lifespan[FastAPI] | None = None,
) -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        lifespan=lifespan or default_lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(v1_meta.router, prefix="/v1")
    app.include_router(v1_providers.router, prefix="/v1")
    app.include_router(v1_chat.router, prefix="/v1")
    return app


app = create_app()
