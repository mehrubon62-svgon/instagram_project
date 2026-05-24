"""Сервис отправки Web Push уведомлений через pywebpush + VAPID."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from pywebpush import WebPushException, webpush
from sqlalchemy.orm import Session

from config import VAPID_CONTACT, VAPID_PRIVATE_KEY, VAPID_PUBLIC_KEY
from models import PushSubscription, SessionLocal


log = logging.getLogger(__name__)


def is_configured() -> bool:
    return bool(VAPID_PRIVATE_KEY and VAPID_PUBLIC_KEY)


def _vapid_claims() -> dict[str, str]:
    return {"sub": VAPID_CONTACT}


def _send_one(sub: PushSubscription, payload: dict[str, Any]) -> bool:
    """Синхронная отправка одного push. True если ок, False если subscription мёртвая."""
    try:
        webpush(
            subscription_info={
                "endpoint": sub.endpoint,
                "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
            },
            data=json.dumps(payload),
            vapid_private_key=VAPID_PRIVATE_KEY,
            vapid_claims=_vapid_claims(),
            timeout=8,
        )
        return True
    except WebPushException as e:
        # 404 / 410 = endpoint больше не существует, можно удалить
        resp = getattr(e, "response", None)
        status = getattr(resp, "status_code", None) if resp is not None else None
        if status in (404, 410):
            return False
        log.warning("WebPush failed (status=%s): %s", status, e)
        return True  # не удаляем — это transient
    except Exception as e:
        log.warning("WebPush unexpected error: %s", e)
        return True


def _push_to_user_sync(user_id: int, payload: dict[str, Any]) -> int:
    """Берём свежую сессию (мы в worker thread), шлём всем подпискам, чистим мертвые."""
    db: Session = SessionLocal()
    try:
        subs = db.query(PushSubscription).filter(PushSubscription.user_id == user_id).all()
        sent = 0
        dead_ids: list[int] = []
        for sub in subs:
            ok = _send_one(sub, payload)
            if ok:
                sent += 1
            else:
                dead_ids.append(sub.id)
        if dead_ids:
            db.query(PushSubscription).filter(PushSubscription.id.in_(dead_ids)).delete(
                synchronize_session=False
            )
            db.commit()
        return sent
    finally:
        db.close()


async def push_to_user(user_id: int, payload: dict[str, Any]) -> int:
    """Async-обёртка. Не блокируем event loop — сетевые вызовы в потоке."""
    if not is_configured():
        return 0
    try:
        return await asyncio.to_thread(_push_to_user_sync, user_id, payload)
    except Exception as e:
        log.warning("push_to_user failed for user=%s: %s", user_id, e)
        return 0
