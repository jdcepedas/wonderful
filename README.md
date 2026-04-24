# Wonderful (MariaCare)

FastAPI API + batch worker + Postgres (**pgvector** + full-text search) + optional **Ollama** / OpenAI chat. AWS/Terraform scaffold for ECR/ECS remains under [`infra/terraform`](infra/terraform).

**Product plan:** [`docs/MARIACARE_PLAN.md`](docs/MARIACARE_PLAN.md)

## Quickstart (Docker Compose)

From the repo root (requires Docker):

```bash
docker compose up --build
```

This starts **Postgres (pgvector)**, runs **Alembic migrations** once, then the **API** on `http://localhost:8000`.

### Load sample data + embeddings

The repo includes [`healthcare_data.json`](healthcare_data.json) at the root. First ingest (truncates table, then loads and embeds — **CPU-heavy** and downloads the embedding model from Hugging Face on first run):

```bash
docker compose --profile ingest run --rm worker --truncate
```

Smoke-test endpoints:

```bash
curl -s "http://localhost:8000/v1/providers/search?q=psychiatry&semantic=false" | head
curl -s "http://localhost:8000/v1/chat" \
  -H "content-type: application/json" \
  -d '{"messages":[{"role":"user","content":"back pain doctor Bucharest"}]}'
```

- Use `semantic=false` for keyword-only ranking when you do not want to load sentence-transformers inside the API container yet.
- With `LLM_PROVIDER=stub` (Compose default), `/v1/chat` answers from search results without calling Ollama/OpenAI.

### Ollama (local LLM + tools)

1. Install [Ollama](https://ollama.com/) on your machine and pull a model, e.g. `ollama pull llama3.2`.
2. Start the stack with:

```bash
LLM_PROVIDER=ollama LLM_BASE_URL=http://host.docker.internal:11434/v1 LLM_MODEL=llama3.2 docker compose up --build
```

Tool-calling quality depends on the model. Keep `/v1/providers/search` as your reliable demo path.

### OpenAI (later)

Set `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, and `LLM_BASE_URL=https://api.openai.com/v1` (or your proxy). **Embeddings:** the DB column is `vector(384)` for the default local model; OpenAI `text-embedding-3-small` needs a **separate migration** if you switch dimensions.

## Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | `postgresql://wonderful:wonderful@postgres:5432/wonderful` in Compose | Async API + worker |
| `EMBEDDING_PROVIDER` | `local` | `local` uses sentence-transformers; `openai` not wired for 384-dim schema |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Must match `vector(384)` in Alembic |
| `LLM_PROVIDER` | `stub` | `stub` \| `ollama` \| `openai` |
| `LLM_BASE_URL` | `http://host.docker.internal:11434/v1` in Compose | OpenAI-compatible base URL |
| `LLM_MODEL` | `llama3.2` | Model id for the LLM provider |

## Python (host, without Docker API)

```bash
cd services/api
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export DATABASE_URL=postgresql://wonderful:wonderful@localhost:5432/wonderful
alembic upgrade head
pytest
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Worker on host:

```bash
cd services/worker
python -m venv .venv && source .venv/bin/activate
pip install -e .
export DATABASE_URL=postgresql://wonderful:wonderful@localhost:5432/wonderful
python -m worker.main --dump-path ../../healthcare_data.json --truncate --limit 200
```

## Terraform (AWS)

See previous sections in [`infra/terraform`](infra/terraform) for ECR/ECS. **Production:** run managed Postgres with the pgvector extension (e.g. RDS where supported), point `DATABASE_URL` at it, and schedule the worker (EventBridge + ECS task).

## Follow-ups

- Stream the MariaCare HTTP dump instead of buffering the whole payload in the worker URL path
- RDS + secrets + CI image push
- Stronger evals for retrieval and tool-use
