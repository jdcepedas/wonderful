from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import Settings, get_settings
from app.db.deps import get_pool
from app.models.provider import ProviderOut, ProviderSummary
from app.services import search_service

router = APIRouter(tags=["providers"])


@router.get("/providers/search", response_model=list[ProviderSummary])
async def search_providers_route(
    pool: asyncpg.Pool = Depends(get_pool),
    settings: Settings = Depends(get_settings),
    q: str = Query("", description="Free text query"),
    location: str | None = Query(None),
    speciality: str | None = Query(None),
    limit: int = Query(10, ge=1, le=50),
    semantic: bool = Query(
        True,
        description="If true, run local sentence-transformers for pgvector similarity (downloads model on first use).",
    ),
) -> list[ProviderSummary]:
    rows = await search_service.search_providers(
        pool,
        settings,
        q=q,
        location=location,
        speciality=speciality,
        limit=limit,
        use_semantic=semantic,
    )
    return search_service.summaries_from_rows(rows)


@router.get("/providers/{provider_id}", response_model=ProviderOut)
async def get_provider_route(
    provider_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
) -> ProviderOut:
    row = await search_service.get_provider(pool, provider_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return search_service.provider_out(row)
