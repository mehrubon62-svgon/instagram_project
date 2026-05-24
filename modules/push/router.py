from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from config import VAPID_PUBLIC_KEY
from models import PushSubscription, User, get_db
from dependencies import get_current_user
from modules.push.schemas import SubscriptionIn, SubscriptionOut, VapidPublicKey
from modules.push.service import is_configured, push_to_user


router = APIRouter(prefix="/push", tags=["Push"])


@router.get("/public-key", response_model=VapidPublicKey)
def public_key():
    if not is_configured():
        raise HTTPException(status_code=503, detail="Web push is not configured on server")
    return VapidPublicKey(public_key=VAPID_PUBLIC_KEY)


@router.post("/subscribe", status_code=201)
def subscribe(
    data: SubscriptionIn,
    user_agent: str | None = Header(default=None, alias="User-Agent"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Сохранить или обновить подписку для текущего юзера/девайса."""
    existing = (
        db.query(PushSubscription)
        .filter(
            PushSubscription.user_id == current_user.id,
            PushSubscription.endpoint == data.endpoint,
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if existing:
        existing.p256dh = data.keys.p256dh
        existing.auth = data.keys.auth
        existing.user_agent = user_agent
        existing.last_used_at = now
        db.commit()
        return {"detail": "Updated", "id": existing.id}

    sub = PushSubscription(
        user_id=current_user.id,
        endpoint=data.endpoint,
        p256dh=data.keys.p256dh,
        auth=data.keys.auth,
        user_agent=user_agent,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return {"detail": "Subscribed", "id": sub.id}


@router.delete("/subscribe")
def unsubscribe(
    endpoint: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(PushSubscription)
        .filter(
            PushSubscription.user_id == current_user.id,
            PushSubscription.endpoint == endpoint,
        )
        .delete()
    )
    db.commit()
    return {"detail": "Unsubscribed", "removed": rows}


@router.get("/me", response_model=list[SubscriptionOut])
def my_subscriptions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items = (
        db.query(PushSubscription)
        .filter(PushSubscription.user_id == current_user.id)
        .all()
    )
    return [
        SubscriptionOut(
            id=s.id,
            endpoint=s.endpoint,
            user_agent=s.user_agent,
            created_at=s.created_at.isoformat(),
        )
        for s in items
    ]


@router.post("/test")
async def test_push(
    current_user: User = Depends(get_current_user),
):
    """Отправить себе тестовый push. Вернёт количество доставленных эндпоинтов."""
    sent = await push_to_user(
        current_user.id,
        {
            "title": "Test push",
            "body": "If you see this — web push is working ✅",
            "url": "/notifications",
            "tag": "test",
        },
    )
    return {"sent": sent}
