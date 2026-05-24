"""Менеджер WebSocket соединений.

Один пользователь может быть подключён с нескольких устройств — храним
множество сокетов на user_id. Все вызовы безопасны для конкурентного
использования благодаря asyncio.Lock.
"""
from __future__ import annotations

import asyncio
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, user_id: int, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections.setdefault(user_id, set()).add(ws)

    async def disconnect(self, user_id: int, ws: WebSocket) -> None:
        async with self._lock:
            sockets = self._connections.get(user_id)
            if not sockets:
                return
            sockets.discard(ws)
            if not sockets:
                self._connections.pop(user_id, None)

    def is_online(self, user_id: int) -> bool:
        return user_id in self._connections

    def online_users(self) -> list[int]:
        return list(self._connections.keys())

    async def send_to_user(self, user_id: int, payload: dict[str, Any]) -> None:
        sockets = list(self._connections.get(user_id, ()))
        for ws in sockets:
            try:
                await ws.send_json(payload)
            except Exception:
                # битый сокет — выкинем
                await self.disconnect(user_id, ws)

    async def send_to_users(self, user_ids: list[int], payload: dict[str, Any]) -> None:
        for uid in user_ids:
            await self.send_to_user(uid, payload)

    async def broadcast(self, payload: dict[str, Any]) -> None:
        for uid in list(self._connections.keys()):
            await self.send_to_user(uid, payload)


manager = ConnectionManager()
