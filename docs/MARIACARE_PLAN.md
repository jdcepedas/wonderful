# MariaCare core functionality (Postgres + pgvector)

This document mirrors the implementation plan for the MariaCare / Wonderful proof of concept. For Cursor task metadata, see the plan file in `.cursor/plans/`.

## Goal

1. **Ingest** — Materialize the slow bulk JSON into **queryable Postgres** (no per-request call to the 5-minute dump).
2. **Search** — **Hybrid retrieval** (structured filters + `tsvector` keyword + **pgvector** semantic similarity).
3. **Agent** — **Chat HTTP API** with LLM **tools** calling search/detail so answers stay grounded.

## PoC inference strategy (local first, OpenAI later)

| Concern | PoC default | Production / later |
|--------|-------------|---------------------|
| **Embeddings** | **sentence-transformers** (e.g. `all-MiniLM-L6-v2`, **384** dims) | OpenAI `text-embedding-3-small` (typically **1536** dims) |
| **Chat** | **Ollama** (OpenAI-compatible `/v1/chat/completions`) | OpenAI Chat Completions |

**Environment variables**

- `EMBEDDING_PROVIDER` — `local` | `openai`
- `LLM_PROVIDER` — `ollama` | `openai` | `stub`
- `LLM_BASE_URL` — e.g. `http://host.docker.internal:11434/v1` for Ollama from Docker Desktop
- `LLM_MODEL` / `EMBEDDING_MODEL`
- `OPENAI_API_KEY` — when using OpenAI providers

**Schema:** `providers.embedding` is `vector(384)` for the default local model; switching embedders requires a migration or rebuild.

## Architecture

```mermaid
flowchart LR
  subgraph batch [Batch]
    W[worker]
    SRC[Dump_URL_or_file]
    EMB[Embed_provider]
    W --> SRC
    W --> EMB
    W --> PG[(Postgres_pgvector)]
    EMB --> W
  end
  subgraph online [Online]
    API[FastAPI]
    LLM[LLM_provider]
    API --> PG
    API --> LLM
  end
  U[User_chat] --> API
```

## Implementation checklist

1. Postgres (pgvector) + Alembic migrations
2. Provider config (`stub` / Ollama / OpenAI) + local embeddings in API and worker
3. Worker: stream ingest + embedding backfill
4. API: `GET /v1/providers/search`, `GET /v1/providers/{id}`
5. API: `POST /v1/chat` with tool loop
6. README: Ollama setup, env matrix, curl examples

## Risks

- Local models may follow tools weakly; `/v1/providers/search` remains the reliable path for demos.
- Embedding dimension is coupled to the model; OpenAI later needs a schema change.
- Worker image grows with PyTorch / sentence-transformers (acceptable for PoC).
