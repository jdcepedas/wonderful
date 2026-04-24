from __future__ import annotations

import json
import logging
from typing import Any

import asyncpg
import httpx

from app.config import Settings
from app.services import search_service

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a healthcare directory assistant for MariaCare.
Only answer using information returned by your tools (search_providers, get_provider).
If tools return no rows, say you could not find a match. When you cite a provider, include their id.
Do not invent addresses, phone numbers, or specialties."""

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_providers",
            "description": "Search doctors/clinics by free text and optional filters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "q": {"type": "string", "description": "Free text (symptoms, name fragments, city)."},
                    "location": {"type": "string", "description": "City or region filter."},
                    "speciality": {"type": "string", "description": "Medical specialty filter."},
                    "limit": {"type": "integer", "default": 8},
                },
                "required": ["q"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_provider",
            "description": "Fetch one provider by database id.",
            "parameters": {
                "type": "object",
                "properties": {"provider_id": {"type": "integer"}},
                "required": ["provider_id"],
            },
        },
    },
]


def _last_user_text(messages: list[dict[str, Any]]) -> str:
    for m in reversed(messages):
        if m.get("role") == "user":
            c = m.get("content")
            if isinstance(c, str):
                return c
            return json.dumps(c)
    return ""


async def _stub_chat(pool: asyncpg.Pool, settings: Settings, messages: list[dict[str, Any]]) -> str:
    text = _last_user_text(messages)
    rows = await search_service.search_providers(
        pool,
        settings,
        q=text[:512] or "doctor",
        limit=8,
        use_semantic=False,
    )
    if not rows:
        return (
            "No matching providers in the database. "
            "Run the ingest worker (`docker compose --profile ingest run --rm worker`) first."
        )
    lines = []
    for r in rows:
        name = f"{r.get('first_name') or ''} {r.get('last_name') or ''}".strip()
        loc = r.get("location") or ""
        spec = r.get("speciality") or ""
        lines.append(f"- {name} ({loc}) — {spec} [id={r['id']}]")
    return "Here are some matches (stub LLM, no external model call):\n" + "\n".join(lines)


async def _execute_tool(
    pool: asyncpg.Pool,
    settings: Settings,
    name: str,
    arguments: dict[str, Any],
) -> Any:
    if name == "search_providers":
        limit = int(arguments.get("limit") or 8)
        return await search_service.search_providers(
            pool,
            settings,
            q=str(arguments.get("q") or ""),
            location=arguments.get("location"),
            speciality=arguments.get("speciality"),
            limit=limit,
            use_semantic=True,
        )
    if name == "get_provider":
        pid = int(arguments["provider_id"])
        row = await search_service.get_provider(pool, pid)
        return row or {"error": "not_found"}
    return {"error": f"unknown_tool:{name}"}


async def _remote_chat(
    pool: asyncpg.Pool,
    settings: Settings,
    messages: list[dict[str, Any]],
) -> str:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if settings.llm_provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        headers["Authorization"] = f"Bearer {settings.openai_api_key}"

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    msgs: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}, *messages]

    async with httpx.AsyncClient(timeout=120.0) as client:
        for _ in range(8):
            payload: dict[str, Any] = {
                "model": settings.llm_model,
                "messages": msgs,
                "tools": TOOL_DEFINITIONS,
                "tool_choice": "auto",
            }
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            choice = data["choices"][0]
            msg = choice.get("message") or {}
            tool_calls = msg.get("tool_calls") or []

            if tool_calls:
                msgs.append(msg)
                for tc in tool_calls:
                    fn = tc.get("function") or {}
                    name = fn.get("name") or ""
                    raw_args = fn.get("arguments") or "{}"
                    try:
                        args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
                    except json.JSONDecodeError:
                        args = {}
                    result = await _execute_tool(pool, settings, name, args)
                    msgs.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.get("id") or name,
                            "content": json.dumps(result, default=str),
                        }
                    )
                continue

            content = msg.get("content")
            if isinstance(content, str) and content.strip():
                return content

            finish = choice.get("finish_reason")
            log.warning("Chat stopped without text: finish_reason=%s body=%s", finish, data)
            return "The model stopped without a final answer. Try rephrasing or use stub mode for demos."

    return "Stopped after too many tool rounds."


async def run_chat(
    pool: asyncpg.Pool,
    settings: Settings,
    messages: list[dict[str, Any]],
) -> str:
    provider = (settings.llm_provider or "stub").lower()
    if provider == "stub":
        return await _stub_chat(pool, settings, messages)
    if provider in ("ollama", "openai"):
        return await _remote_chat(pool, settings, messages)
    raise ValueError(f"Unsupported LLM_PROVIDER={settings.llm_provider!r}")
