"""Web Push notification sending service via pywebpush + VAPID."""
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
    """Send a single push synchronously. True if sent, False if the subscription is dead."""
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
        # 404 / 410 = endpoint no longer exists, safe to remove
        resp = getattr(e, "response", None)
        status = getattr(resp, "status_code", None) if resp is not None else None
        if status in (404, 410):
            return False
        log.warning("WebPush failed (status=%s): %s", status, e)
        return True  # don't delete — looks transient
    except Exception as e:
        log.warning("WebPush unexpected error: %s", e)
        return True


def _push_to_user_sync(user_id: int, payload: dict[str, Any]) -> int:
    """Open a fresh session (we're in a worker thread), send to all subscriptions, prune the dead ones."""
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
    """Async wrapper. Doesn't block the event loop — network calls run on a thread."""
    if not is_configured():
        return 0
    try:
        return await asyncio.to_thread(_push_to_user_sync, user_id, payload)
    except Exception as e:
        log.warning("push_to_user failed for user=%s: %s", user_id, e)
        return 0
