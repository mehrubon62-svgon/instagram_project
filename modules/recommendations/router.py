from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User
from dependencies import get_current_user
from config import EMBEDDING_BACKEND
from modules.posts.crud import get_post
from modules.posts.router import _serialize_post
from modules.recommendations.schemas import (
    ScoredPost,
    RecommendedPosts,
    RecommendedUser,
    RecommendedUsers,
    SimilarPosts,
)
from modules.recommendations.crud import (
    build_user_tag_profile,
    build_user_vector,
    fetch_candidates,
    score_post,
    diversify,
    find_similar_posts,
    recommend_users,
)


router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


def _emb_backend() -> str:
    return EMBEDDING_BACKEND


@router.get("/posts", response_model=RecommendedPosts)
def recommended_feed(
    limit: int = Query(20, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Персонализированная лента Explore.

    Скоринг = популярность + свежесть + совпадение с профилем интересов
    + бонус за подписку на автора - штраф за уже виденное.
    Re-ranking: не больше 2 постов подряд от одного автора.
    """
    profile = build_user_tag_profile(db, current_user.id)
    user_vec = build_user_vector(db, current_user.id)
    candidates = fetch_candidates(db, current_user.id)

    scored = []
    for post in candidates:
        score, reasons = score_post(db, current_user.id, post, profile, user_vec, jitter=2.0)
        scored.append((post, score, reasons))

    # Сортировка по скору
    scored.sort(key=lambda x: x[1], reverse=True)
    # Ограничим топ перед диверсификацией, чтобы не тратить время
    scored = scored[: limit * 4]
    scored = diversify(scored, max_per_author=2)
    scored = scored[:limit]

    items = [
        ScoredPost(
            post=_serialize_post(db, post, current_user.id),
            score=round(score, 3),
            reasons=reasons,
        )
        for post, score, reasons in scored
    ]
    return RecommendedPosts(items=items)


@router.get("/posts/similar/{post_id}", response_model=SimilarPosts)
def similar_to_post(
    post_id: int,
    limit: int = Query(20, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Похожие посты — через общие хештеги и со-лайки."""
    seed = get_post(db, post_id)
    if not seed:
        raise HTTPException(status_code=404, detail="Post not found")

    scored = find_similar_posts(db, current_user.id, seed, limit)
    items = [
        ScoredPost(
            post=_serialize_post(db, post, current_user.id),
            score=round(score, 3),
            reasons=reasons,
        )
        for post, score, reasons in scored
    ]
    return SimilarPosts(items=items)


@router.get("/users", response_model=RecommendedUsers)
def recommended_users(
    limit: int = Query(20, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Кого зафолловить.

    Источники:
    1) Friends-of-friends — кого фолловят твои подписки
    2) Авторы с пересечением тегов с твоим профилем
    """
    rows = recommend_users(db, current_user.id, limit)
    items = [
        RecommendedUser(
            user=u,
            score=round(score, 3),
            mutual_followers=mutual,
            common_interests=common,
            reasons=reasons,
        )
        for u, score, mutual, common, reasons in rows
    ]
    return RecommendedUsers(items=items)


@router.get("/posts/{post_id}/why")
def why_recommended(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Объясняет, почему данный пост попал бы в рекомендации именно тебе."""
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    profile = build_user_tag_profile(db, current_user.id)
    user_vec = build_user_vector(db, current_user.id)
    score, reasons = score_post(db, current_user.id, post, profile, user_vec)

    return {
        "post_id": post.id,
        "score": round(score, 3),
        "reasons": reasons,
        "your_top_interests": profile.most_common(10),
        "embedding_backend": _emb_backend(),
    }
