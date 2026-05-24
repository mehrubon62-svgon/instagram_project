from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, Post, Comment, Reel, Story
from dependencies import require_admin
from modules.users.schemas import UserPublic
from modules.users.crud import get_user_by_id
from modules.posts.crud import _refresh_embedding, extract_hashtags
from modules.ml.cache import profile_cache, user_vector_cache


router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats")
def stats(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return {
        "users": db.query(User).count(),
        "active_users": db.query(User).filter(User.is_active.is_(True)).count(),
        "posts": db.query(Post).count(),
        "comments": db.query(Comment).count(),
        "reels": db.query(Reel).count(),
        "stories": db.query(Story).count(),
    }


@router.get("/users", response_model=list[UserPublic])
def all_users(
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return db.query(User).offset(offset).limit(limit).all()


@router.post("/users/{user_id}/deactivate")
def deactivate(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    db.commit()
    return {"detail": "User deactivated"}


@router.post("/users/{user_id}/activate")
def activate(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = True
    db.commit()
    return {"detail": "User activated"}


@router.post("/users/{user_id}/verify")
def verify(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_verified = True
    db.commit()
    return {"detail": "User verified"}


@router.post("/users/{user_id}/unverify")
def unverify(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_verified = False
    db.commit()
    return {"detail": "User unverified"}



@router.post("/recommendations/rebuild-embeddings")
def rebuild_embeddings(
    only_missing: bool = Query(True, description="Если true — только посты без эмбеддинга"),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """
    Пересчитать embeddings для постов. Запускать после смены EMBEDDING_BACKEND
    или после миграции, добавившей колонку embedding.
    """
    q = db.query(Post)
    if only_missing:
        q = q.filter(Post.embedding.is_(None))
    posts = q.all()
    updated = 0
    for p in posts:
        tags = extract_hashtags(p.caption)
        _refresh_embedding(db, p, tags)
        updated += 1
    db.commit()
    profile_cache.clear()
    user_vector_cache.clear()
    return {"detail": "Embeddings rebuilt", "updated": updated}


@router.post("/recommendations/cache-clear")
def clear_reco_cache(_admin: User = Depends(require_admin)):
    profile_cache.clear()
    user_vector_cache.clear()
    return {"detail": "Recommendations cache cleared"}



@router.post("/posts/recompute-counters")
def recompute_post_counters(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """
    Бэкфилл: пересчитать likes_count / comments_count / saves_count / reposts_count
    для всех постов. Использовать после миграции или когда счётчики разъехались.
    """
    from models import Like, TargetType, Save

    posts = db.query(Post).all()
    for p in posts:
        p.likes_count = (
            db.query(Like)
            .filter(Like.target_type == TargetType.post, Like.target_id == p.id)
            .count()
        )
        p.comments_count = db.query(Comment).filter(Comment.post_id == p.id).count()
        p.saves_count = db.query(Save).filter(Save.post_id == p.id).count()
        p.reposts_count = (
            db.query(Post)
            .filter(Post.is_repost.is_(True), Post.repost_of_id == p.id)
            .count()
        )
    db.commit()
    return {"detail": "Counters recomputed", "posts": len(posts)}
