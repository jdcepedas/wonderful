from __future__ import annotations

from typing import Any

import asyncpg

from app.config import Settings
from app.models.provider import ProviderOut, ProviderSummary
from app.services import embeddings as embedding_module


async def search_providers(
    pool: asyncpg.Pool,
    settings: Settings,
    *,
    q: str | None = None,
    location: str | None = None,
    speciality: str | None = None,
    limit: int = 10,
    use_semantic: bool = True,
) -> list[dict[str, Any]]:
    q = (q or "").strip()
    limit = max(1, min(limit, 50))

    emb_literal: str | None = None
    if use_semantic:
        text_for_embedding = " ".join(
            x for x in [q, (speciality or "").strip(), (location or "").strip()] if x
        ).strip()
        if text_for_embedding:
            emb_literal = await embedding_module.embed_text(settings, text_for_embedding)

    sql = """
SELECT
  id,
  source_key,
  first_name,
  last_name,
  clinic_name,
  location,
  speciality,
  address,
  phone,
  email,
  postal_code,
  county,
  years_experience,
  education,
  languages,
  availability,
  rating,
  COALESCE(
    CASE
      WHEN NULLIF(trim(COALESCE($1::text, '')), '') IS NULL THEN NULL
      ELSE ts_rank_cd(search_vector, plainto_tsquery('english', trim($1::text)))
    END,
    0
  ) AS fts,
  CASE
    WHEN embedding IS NOT NULL
      AND $2::text IS NOT NULL
      AND trim($2::text) <> ''
    THEN 1 - (embedding <=> $2::vector)
    ELSE 0
  END AS vs
FROM providers
WHERE (
  NULLIF(trim(COALESCE($1::text, '')), '') IS NULL
  OR search_vector @@ plainto_tsquery('english', trim($1::text))
)
AND ($3::text IS NULL OR location ILIKE '%' || $3::text || '%')
AND ($4::text IS NULL OR speciality ILIKE '%' || $4::text || '%')
ORDER BY (fts * 0.45 + vs * 0.55) DESC NULLS LAST, rating DESC NULLS LAST
LIMIT $5::int
"""

    async with pool.acquire() as conn:
        rows = await conn.fetch(sql, q or "", emb_literal, location, speciality, limit)

    out: list[dict[str, Any]] = []
    for r in rows:
        d = dict(r)
        fts = float(d.pop("fts", 0) or 0)
        vs = float(d.pop("vs", 0) or 0)
        d["score"] = fts * 0.45 + vs * 0.55
        out.append(d)
    return out


async def get_provider(pool: asyncpg.Pool, provider_id: int) -> dict[str, Any] | None:
    sql = """
SELECT
  id,
  source_key,
  first_name,
  last_name,
  clinic_name,
  location,
  speciality,
  address,
  phone,
  email,
  postal_code,
  county,
  years_experience,
  education,
  languages,
  availability,
  rating
FROM providers
WHERE id = $1::bigint
"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow(sql, provider_id)
    return dict(row) if row else None


def summaries_from_rows(rows: list[dict[str, Any]]) -> list[ProviderSummary]:
    summaries: list[ProviderSummary] = []
    for r in rows:
        summaries.append(
            ProviderSummary(
                id=r["id"],
                first_name=r.get("first_name"),
                last_name=r.get("last_name"),
                clinic_name=r.get("clinic_name"),
                location=r.get("location"),
                speciality=r.get("speciality"),
                score=float(r.get("score", 0.0)),
            )
        )
    return summaries


def provider_out(row: dict[str, Any]) -> ProviderOut:
    return ProviderOut.from_record(row)
