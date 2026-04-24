from __future__ import annotations

import asyncio
import logging

from app.config import Settings

log = logging.getLogger(__name__)

_model = None


def _get_local_model(model_name: str):
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        log.info("Loading embedding model %s", model_name)
        _model = SentenceTransformer(model_name)
    return _model


def _encode_local(model_name: str, text: str) -> str:
    model = _get_local_model(model_name)
    vec = model.encode([text], normalize_embeddings=True)[0]
    return "[" + ",".join(str(float(x)) for x in vec.tolist()) + "]"


async def embed_text(settings: Settings, text: str) -> str | None:
    t = (text or "").strip()
    if not t:
        return None
    if settings.embedding_provider == "openai":
        raise NotImplementedError(
            "OpenAI embeddings are not wired for this PoC (schema is vector(384)). "
            "Use EMBEDDING_PROVIDER=local or add a migration for 1536-dim embeddings."
        )
    return await asyncio.to_thread(_encode_local, settings.embedding_model, t)
