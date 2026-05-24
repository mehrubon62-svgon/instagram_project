"""Аутентификация WebSocket подключения по JWT.

Токен можно передать одним из способов:
- query-параметр ?token=<jwt>
- subprotocol "bearer.<jwt>"
- header "Authorization: Bearer <jwt>" (если клиент его умеет ставить)
"""
from __future__ import annotations

from fastapi import WebSocket
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from config import SECRET_KEY, ALGORITHM
from models import User


def _extract_token(ws: WebSocket) -> str | None:
    token = ws.query_params.get("token")
    if token:
        return token

    auth = ws.headers.get("authorization")
    if auth and auth.lower().startswith("bearer "):
        return auth.split(" ", 1)[1].strip()

    sub_protocols = ws.headers.get("sec-websocket-protocol", "")
    for part in (p.strip() for p in sub_protocols.split(",") if p.strip()):
        if part.startswith("bearer."):
            return part[len("bearer."):]
    return None


async def authenticate_ws(ws: WebSocket, db: Session) -> User | None:
    """Возвращает User или None. В случае None — вызывающий должен закрыть сокет 4401."""
    token = _extract_token(ws)
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        sub = payload.get("sub")
        if sub is None:
            return None
        user_id = int(sub)
    except (JWTError, ValueError):
        return None

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        return None
    return user
