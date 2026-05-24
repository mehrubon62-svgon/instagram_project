from pydantic import BaseModel


class SubscriptionKeys(BaseModel):
    p256dh: str
    auth: str


class SubscriptionIn(BaseModel):
    endpoint: str
    keys: SubscriptionKeys


class SubscriptionOut(BaseModel):
    id: int
    endpoint: str
    user_agent: str | None
    created_at: str

    class Config:
        from_attributes = True


class VapidPublicKey(BaseModel):
    public_key: str
