from __future__ import annotations

from typing import Any

import asyncpg
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.db.deps import get_pool
from app.services.chat_service import run_chat

router = APIRouter(tags=["chat"])


class ChatRequest(BaseModel):
    messages: list[dict[str, Any]] = Field(
        default_factory=list,
        description="OpenAI-style chat messages (role/content).",
    )


class ChatResponse(BaseModel):
    message: str


@router.post("/chat", response_model=ChatResponse)
async def chat_route(
    body: ChatRequest,
    pool: asyncpg.Pool = Depends(get_pool),
    settings: Settings = Depends(get_settings),
) -> ChatResponse:
    text = await run_chat(pool, settings, body.messages)
    return ChatResponse(message=text)
