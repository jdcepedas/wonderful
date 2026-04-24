from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app


class _FakeAcquire:
    def __init__(self, conn: "_FakeConn") -> None:
        self._conn = conn

    async def __aenter__(self) -> "_FakeConn":
        return self._conn

    async def __aexit__(self, *args: object) -> None:
        return None


class _FakeConn:
    async def fetch(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return []

    async def fetchrow(self, *args: Any, **kwargs: Any) -> dict[str, Any] | None:
        return None


class FakePool:
    """Minimal pool stub so routes can run without Postgres in unit tests."""

    def __init__(self, rows: list[dict[str, Any]] | None = None) -> None:
        self._rows = rows or []

    def acquire(self) -> _FakeAcquire:
        return _FakeAcquire(_FakeConnWithRows(self._rows))


class _FakeConnWithRows(_FakeConn):
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = rows

    async def fetch(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return list(self._rows)

    async def fetchrow(self, *args: Any, **kwargs: Any) -> dict[str, Any] | None:
        pid: int | None = None
        if args and isinstance(args[-1], int):
            pid = args[-1]
        if pid is None:
            return None
        for r in self._rows:
            if r.get("id") == pid:
                return r
        return None


def make_test_client(fake_rows: list[dict[str, Any]] | None = None) -> TestClient:
    @asynccontextmanager
    async def test_lifespan(app: FastAPI):
        app.state.pool = FakePool(fake_rows or [])
        yield

    app = create_app(lifespan=test_lifespan)
    return TestClient(app)
