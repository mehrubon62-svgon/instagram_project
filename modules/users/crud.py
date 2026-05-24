import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
from sqlalchemy.orm import Session

from models import User, RoleEnum, RefreshToken, Follow, FollowStatus, Post
from config import REFRESH_TOKEN_EXPIRE_DAYS


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def create_user(
    db: Session,
    username: str,
    email: str,
    password: str,
    full_name: str | None = None,
    role: RoleEnum = RoleEnum.user,
) -> User:
    user = User(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        full_name=full_name,
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user_id: int, **fields) -> User | None:
    user = get_user_by_id(db, user_id)
    if not user:
        return None
    for key, value in fields.items():
        if value is not None:
            setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, new_password: str) -> None:
    user.hashed_password = hash_password(new_password)
    db.commit()


def search_users(db: Session, query: str, limit: int = 20) -> list[User]:
    q = f"%{query.lower()}%"
    return (
        db.query(User)
        .filter(
            (User.username.ilike(q)) | (User.full_name.ilike(q))
        )
        .filter(User.is_active.is_(True))
        .limit(limit)
        .all()
    )


def get_user_stats(db: Session, user_id: int) -> dict:
    posts_count = (
        db.query(Post)
        .filter(Post.user_id == user_id, Post.is_archived.is_(False))
        .count()
    )
    followers_count = (
        db.query(Follow)
        .filter(
            Follow.following_id == user_id,
            Follow.status == FollowStatus.accepted,
        )
        .count()
    )
    following_count = (
        db.query(Follow)
        .filter(
            Follow.follower_id == user_id,
            Follow.status == FollowStatus.accepted,
        )
        .count()
    )
    return {
        "posts_count": posts_count,
        "followers_count": followers_count,
        "following_count": following_count,
    }


def get_follow(db: Session, follower_id: int, following_id: int) -> Follow | None:
    return (
        db.query(Follow)
        .filter(
            Follow.follower_id == follower_id,
            Follow.following_id == following_id,
        )
        .first()
    )


# ---- Refresh tokens ----

def create_refresh_token(db: Session, user_id: int) -> RefreshToken:
    token = secrets.token_urlsafe(48)
    expires_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    rt = RefreshToken(user_id=user_id, token=token, expires_at=expires_at)
    db.add(rt)
    db.commit()
    db.refresh(rt)
    return rt


def get_refresh_token(db: Session, token: str) -> RefreshToken | None:
    return db.query(RefreshToken).filter(RefreshToken.token == token).first()


def revoke_refresh_token(db: Session, token: str) -> bool:
    rt = get_refresh_token(db, token)
    if not rt:
        return False
    rt.revoked = True
    db.commit()
    return True


def revoke_all_user_tokens(db: Session, user_id: int) -> None:
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False)
    ).update({"revoked": True})
    db.commit()
