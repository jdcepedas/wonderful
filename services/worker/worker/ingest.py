from __future__ import annotations

import asyncio
import hashlib
import io
import json
import logging
from collections.abc import Iterator
from typing import Any

import httpx
import ijson
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

log = logging.getLogger(__name__)


def source_key(row: dict[str, Any]) -> str:
    payload = json.dumps(
        {
            "email": row.get("email"),
            "clinic_name": row.get("clinic_name"),
            "first_name": row.get("first_name"),
            "last_name": row.get("last_name"),
            "location": row.get("location"),
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_search_document(row: dict[str, Any]) -> str:
    parts = [
        str(row.get("first_name") or ""),
        str(row.get("last_name") or ""),
        str(row.get("clinic_name") or ""),
        str(row.get("location") or ""),
        str(row.get("county") or ""),
        str(row.get("speciality") or ""),
        str(row.get("education") or ""),
        str(row.get("address") or ""),
    ]
    langs = row.get("languages")
    if isinstance(langs, list):
        parts.append(" ".join(str(x) for x in langs))
    return " ".join(p for p in parts if p).strip()


def _iter_items_from_file(path: str) -> Iterator[dict[str, Any]]:
    with open(path, "rb") as f:
        yield from ijson.items(f, "item")


def _load_items_from_url(url: str) -> list[dict[str, Any]]:
    """PoC: loads full response into memory (MariaCare dump is huge in prod — replace with streaming)."""
    with httpx.Client(timeout=600.0) as client:
        r = client.get(url)
        r.raise_for_status()
        buf = io.BytesIO(r.content)
        return list(ijson.items(buf, "item"))


def _safe_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


async def run_ingest(
    dsn: str,
    *,
    dump_path: str | None,
    dump_url: str | None,
    dry_run: bool,
    limit: int | None,
    truncate: bool,
    embedding_model: str,
) -> int:
    if dump_path:
        record_iter: Iterator[dict[str, Any]] = _iter_items_from_file(dump_path)
    elif dump_url:
        record_iter = iter(_load_items_from_url(dump_url))
    else:
        raise ValueError("Provide MARIACARE_DUMP_PATH or MARIACARE_DUMP_URL")

    inserted = 0
    if dry_run:
        for row in record_iter:
            _ = source_key(row)
            inserted += 1
            if limit and inserted >= limit:
                break
        log.info("dry-run: would process %s rows", inserted)
        return inserted

    sql = """
INSERT INTO providers (
  source_key, first_name, last_name, clinic_name, location, speciality,
  address, phone, email, postal_code, county, years_experience, education,
  languages, availability, rating, search_document
) VALUES (
  %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s
)
ON CONFLICT (source_key) DO UPDATE SET
  first_name = EXCLUDED.first_name,
  last_name = EXCLUDED.last_name,
  clinic_name = EXCLUDED.clinic_name,
  location = EXCLUDED.location,
  speciality = EXCLUDED.speciality,
  address = EXCLUDED.address,
  phone = EXCLUDED.phone,
  email = EXCLUDED.email,
  postal_code = EXCLUDED.postal_code,
  county = EXCLUDED.county,
  years_experience = EXCLUDED.years_experience,
  education = EXCLUDED.education,
  languages = EXCLUDED.languages,
  availability = EXCLUDED.availability,
  rating = EXCLUDED.rating,
  search_document = EXCLUDED.search_document
RETURNING id
"""

    ids: list[int] = []
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            if truncate:
                cur.execute("DELETE FROM providers")
            for row in record_iter:
                sk = source_key(row)
                langs = row.get("languages")
                if not isinstance(langs, list):
                    langs = []
                doc = build_search_document(row)
                cur.execute(
                    sql,
                    (
                        sk,
                        row.get("first_name"),
                        row.get("last_name"),
                        row.get("clinic_name"),
                        row.get("location"),
                        row.get("speciality"),
                        row.get("address"),
                        row.get("phone"),
                        row.get("email"),
                        str(row.get("postal_code") or ""),
                        row.get("county"),
                        _safe_int(row.get("years_experience")),
                        row.get("education"),
                        Json(langs),
                        row.get("availability"),
                        _safe_float(row.get("rating")),
                        doc,
                    ),
                )
                rid = cur.fetchone()
                assert rid is not None
                ids.append(int(rid["id"]))
                inserted += 1
                if limit and inserted >= limit:
                    break
        conn.commit()

    log.info("Upserted %s rows; computing embeddings for %s ids", inserted, len(ids))
    await embed_batch(dsn, ids, embedding_model)
    return inserted


def _encode_vectors(model_name: str, texts: list[str]) -> list[str]:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)
    vecs = model.encode(texts, normalize_embeddings=True)
    out: list[str] = []
    for v in vecs:
        out.append("[" + ",".join(str(float(x)) for x in v.tolist()) + "]")
    return out


async def embed_batch(dsn: str, ids: list[int], model_name: str, batch_size: int = 32) -> None:
    if not ids:
        return
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            for i in range(0, len(ids), batch_size):
                chunk = ids[i : i + batch_size]
                cur.execute(
                    "SELECT id, search_document FROM providers WHERE id = ANY(%s)",
                    (chunk,),
                )
                rows = cur.fetchall()
                texts = [r["search_document"] or "" for r in rows]
                vectors = await asyncio.to_thread(_encode_vectors, model_name, texts)
                for r, vec in zip(rows, vectors, strict=True):
                    cur.execute(
                        "UPDATE providers SET embedding = %s::vector WHERE id = %s",
                        (vec, r["id"]),
                    )
        conn.commit()
    log.info("Embeddings updated for %s rows", len(ids))
