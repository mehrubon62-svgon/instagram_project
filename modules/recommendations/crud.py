"""Scoring and candidate generation for recommendations.

Formula used:
    score(post) = w_pop * popularity
                + w_fresh * freshness_decay
                + w_tag  * tag_overlap
                + w_emb  * embedding_similarity
                - w_seen * already_seen_penalty
                + w_follow_boost * is_followed_author

See the module README or /recommendations/posts/{id}/why for a per-post breakdown.
"""
from __future__ import annotations

import math
from collections import Counter
from datetime import datetime, timedelta, timezone

import numpy as np
from sqlalchemy import func, or_, and_
from sqlalchemy.orm import Session, selectinload

from models import (
    Post,
    PostHashtag,
    Hashtag,
    Like,
    Save,
    Comment,
    Follow,
    FollowStatus,
    RecentView,
    Block,
    User,
    TargetType,
)
from modules.ml.embeddings import deserialize, cosine_similarity
from modules.ml.cache import profile_cache, user_vector_cache


# ===== Formula weights =====
W_POP = 1.0
W_FRESH = 1.0
W_TAG = 0.6
W_EMB = 3.0  # cosine is in [-1, 1], so we give it a higher weight
W_SEEN_PENALTY = 100.0
W_FOLLOW_BOOST = 2.0


# ---- Helpers ----

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _hours_old(post: Post) -> float:
    created = post.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return max(0.0, (_utcnow() - created).total_seconds() / 3600)


# ---- 1. User interest profile ----

def build_user_tag_profile(db: Session, user_id: int, history_size: int = 50) -> Counter:
    """
    Take the most recent posts the user has interacted with (like / save / comment / view),
    and aggregate all their hashtags into a Counter.

    That's the "interest profile" — a {tag: weight} dictionary.
    Cached in memory for 5 minutes.
    """
    cached = profile_cache.get(user_id)
    if cached is not None:
        return cached

    interaction_post_ids: list[int] = []

    # Likes on posts
    like_post_ids = (
        db.query(Like.target_id)
        .filter(Like.user_id == user_id, Like.target_type == TargetType.post)
        .order_by(Like.created_at.desc())
        .limit(history_size)
        .all()
    )
    interaction_post_ids.extend(pid for (pid,) in like_post_ids)

    # Saves (more important — count them twice for double weight)
    save_post_ids = (
        db.query(Save.post_id)
        .filter(Save.user_id == user_id)
        .order_by(Save.created_at.desc())
        .limit(history_size)
        .all()
    )
    for (pid,) in save_post_ids:
        interaction_post_ids.append(pid)
        interaction_post_ids.append(pid)

    # Comments
    comment_post_ids = (
        db.query(Comment.post_id)
        .filter(Comment.user_id == user_id)
        .order_by(Comment.created_at.desc())
        .limit(history_size)
        .all()
    )
    interaction_post_ids.extend(pid for (pid,) in comment_post_ids)

    # Recent views — weak signal, count every other one (~half weight)
    view_post_ids = (
        db.query(RecentView.post_id)
        .filter(RecentView.user_id == user_id)
        .order_by(RecentView.viewed_at.desc())
        .limit(history_size)
        .all()
    )
    # every second
    interaction_post_ids.extend([pid for (pid,) in view_post_ids[::2]])

    if not interaction_post_ids:
        return Counter()

    rows = (
        db.query(Hashtag.name)
        .join(PostHashtag, PostHashtag.hashtag_id == Hashtag.id)
        .filter(PostHashtag.post_id.in_(interaction_post_ids))
        .all()
    )
    profile = Counter(name for (name,) in rows)
    profile_cache.set(user_id, profile)
    return profile


# ---- 2. Candidates ----

def fetch_candidates(
    db: Session,
    user_id: int,
    days: int = 14,
    limit: int = 500,
) -> list[Post]:
    """
    Take public, non-archived posts from the last N days,
    excluding the user's own posts and any blocked users.
    """
    cutoff = _utcnow() - timedelta(days=days)

    # Blocked user IDs (both directions)
    blocked_pairs = db.query(Block).filter(
        or_(Block.blocker_id == user_id, Block.blocked_id == user_id)
    ).all()
    excluded_user_ids = {user_id}
    for b in blocked_pairs:
        excluded_user_ids.add(b.blocker_id)
        excluded_user_ids.add(b.blocked_id)

    return (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .join(User, User.id == Post.user_id)
        .filter(
            Post.is_archived.is_(False),
            Post.created_at >= cutoff,
            User.is_active.is_(True),
            User.is_private.is_(False),
            ~Post.user_id.in_(excluded_user_ids),
        )
        .order_by(Post.created_at.desc())
        .limit(limit)
        .all()
    )


# ---- 3. Score components ----

def popularity_score(db: Session, post_id: int) -> tuple[float, dict]:
    likes = (
        db.query(func.count(Like.id))
        .filter(Like.target_type == TargetType.post, Like.target_id == post_id)
        .scalar()
        or 0
    )
    saves = db.query(func.count(Save.id)).filter(Save.post_id == post_id).scalar() or 0
    comments = db.query(func.count(Comment.id)).filter(Comment.post_id == post_id).scalar() or 0

    score = math.log1p(likes) + 2.0 * math.log1p(saves) + 1.5 * math.log1p(comments)
    return score, {"likes": likes, "saves": saves, "comments": comments}


def freshness_score(post: Post) -> float:
    # Exponential decay: half-weight every 24 hours
    return math.exp(-_hours_old(post) / 24.0)


def tag_overlap_score(post: Post, profile: Counter) -> tuple[float, list[str]]:
    if not profile:
        return 0.0, []
    tags = [ph.hashtag.name for ph in post.hashtags]
    matched = [t for t in tags if profile.get(t, 0) > 0]
    score = sum(profile.get(t, 0) for t in tags)
    return float(score), matched


def seen_recently_penalty(db: Session, user_id: int, post_id: int) -> bool:
    return (
        db.query(RecentView)
        .filter(RecentView.user_id == user_id, RecentView.post_id == post_id)
        .first()
        is not None
    )


def is_followed_author(db: Session, user_id: int, author_id: int) -> bool:
    return (
        db.query(Follow)
        .filter(
            Follow.follower_id == user_id,
            Follow.following_id == author_id,
            Follow.status == FollowStatus.accepted,
        )
        .first()
        is not None
    )


# ---- Embedding profile ----

def build_user_vector(db: Session, user_id: int, history_size: int = 30) -> np.ndarray | None:
    """
    User's profile in embedding space: the average (normalized) vector
    of their recent likes and saves. Cached for 5 minutes.
    """
    cached = user_vector_cache.get(user_id)
    if cached is not None:
        return cached

    liked_ids = [
        pid
        for (pid,) in db.query(Like.target_id)
        .filter(Like.user_id == user_id, Like.target_type == TargetType.post)
        .order_by(Like.created_at.desc())
        .limit(history_size)
        .all()
    ]
    saved_ids = [
        pid
        for (pid,) in db.query(Save.post_id)
        .filter(Save.user_id == user_id)
        .order_by(Save.created_at.desc())
        .limit(history_size)
        .all()
    ]
    interesting_ids = list(dict.fromkeys(liked_ids + saved_ids))
    if not interesting_ids:
        user_vector_cache.set(user_id, None)
        return None

    posts = (
        db.query(Post.embedding, Post.embedding_dim)
        .filter(Post.id.in_(interesting_ids), Post.embedding.isnot(None))
        .all()
    )
    vectors = [deserialize(blob, dim) for blob, dim in posts]
    vectors = [v for v in vectors if v is not None]
    if not vectors:
        user_vector_cache.set(user_id, None)
        return None

    mean = np.mean(np.stack(vectors), axis=0)
    norm = float(np.linalg.norm(mean))
    if norm > 0:
        mean = mean / norm

    user_vector_cache.set(user_id, mean)
    return mean


def embedding_score(post: Post, user_vec: np.ndarray | None) -> float:
    if user_vec is None or post.embedding is None or post.embedding_dim is None:
        return 0.0
    post_vec = deserialize(post.embedding, post.embedding_dim)
    if post_vec is None:
        return 0.0
    return cosine_similarity(user_vec, post_vec)


# ---- 4. Final score ----

def score_post(
    db: Session,
    user_id: int,
    post: Post,
    profile: Counter,
    user_vec: np.ndarray | None = None,
    jitter: float = 0.0,
) -> tuple[float, list[str]]:
    """Returns (score, reasons), where reasons is a list of short human-readable explanations.

    jitter > 0 adds random noise to the score so that repeated requests
    return a slightly different ordering (For You feed shuffle).
    """
    pop, pop_stats = popularity_score(db, post.id)
    fresh = freshness_score(post)
    tag_score, matched_tags = tag_overlap_score(post, profile)
    emb_sim = embedding_score(post, user_vec)
    already_seen = seen_recently_penalty(db, user_id, post.id)
    followed = is_followed_author(db, user_id, post.user_id)

    score = (
        W_POP * pop
        + W_FRESH * fresh
        + W_TAG * tag_score
        + W_EMB * emb_sim
        + (W_FOLLOW_BOOST if followed else 0.0)
        - (W_SEEN_PENALTY if already_seen else 0.0)
    )

    if jitter > 0:
        import random as _random
        score += _random.uniform(-jitter, jitter)

    reasons: list[str] = []
    if matched_tags:
        top = ", ".join(f"#{t}" for t in matched_tags[:3])
        reasons.append(f"Matches your interests: {top}")
    if emb_sim > 0.3:
        reasons.append(f"Semantically close to what you like (sim={emb_sim:.2f})")
    if followed:
        reasons.append("You follow the author")
    if pop_stats["likes"] >= 10 or pop_stats["saves"] >= 3:
        reasons.append(f"Popular: {pop_stats['likes']} likes, {pop_stats['saves']} saves")
    if fresh > 0.5:
        reasons.append("Fresh post")
    if already_seen:
        reasons.append("You've already seen this post — ranked lower")

    return score, reasons


# ---- 5. Re-ranking: diversity ----

def diversify(scored: list[tuple[Post, float, list[str]]], max_per_author: int = 2):
    """No more than N posts in a row from the same author."""
    seen: dict[int, int] = {}
    out: list[tuple[Post, float, list[str]]] = []
    for post, score, reasons in scored:
        if seen.get(post.user_id, 0) >= max_per_author:
            continue
        seen[post.user_id] = seen.get(post.user_id, 0) + 1
        out.append((post, score, reasons))
    return out


# ===== Similar posts =====

def find_similar_posts(
    db: Session, user_id: int, seed_post: Post, limit: int = 20
) -> list[tuple[Post, float, list[str]]]:
    """
    Similar posts via three signals:
    1) Co-occurrence through likes
    2) Hashtag overlap
    3) Closeness in embedding space
    """
    seed_tags = {ph.hashtag.name for ph in seed_post.hashtags}
    seed_vec = deserialize(seed_post.embedding, seed_post.embedding_dim)

    # Tag-based candidates
    if seed_tags:
        tag_candidates = (
            db.query(Post)
            .options(
                selectinload(Post.author),
                selectinload(Post.media),
                selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
            )
            .join(PostHashtag, PostHashtag.post_id == Post.id)
            .join(Hashtag, Hashtag.id == PostHashtag.hashtag_id)
            .filter(
                Hashtag.name.in_(seed_tags),
                Post.id != seed_post.id,
                Post.is_archived.is_(False),
            )
            .distinct()
            .limit(200)
            .all()
        )
    else:
        tag_candidates = []

    # Co-likes candidates: users who liked the seed, and what else they liked
    seed_likers = (
        db.query(Like.user_id)
        .filter(Like.target_type == TargetType.post, Like.target_id == seed_post.id)
        .all()
    )
    liker_ids = [u for (u,) in seed_likers]

    co_likes_map: Counter = Counter()
    if liker_ids:
        rows = (
            db.query(Like.target_id, func.count(Like.id))
            .filter(
                Like.target_type == TargetType.post,
                Like.user_id.in_(liker_ids),
                Like.target_id != seed_post.id,
            )
            .group_by(Like.target_id)
            .order_by(func.count(Like.id).desc())
            .limit(200)
            .all()
        )
        co_likes_map = Counter({pid: cnt for pid, cnt in rows})

    # Merge
    candidate_ids = {p.id for p in tag_candidates} | set(co_likes_map.keys())
    if not candidate_ids:
        return []

    posts_map = {p.id: p for p in tag_candidates}
    missing = candidate_ids - set(posts_map.keys())
    if missing:
        rest = (
            db.query(Post)
            .options(
                selectinload(Post.author),
                selectinload(Post.media),
                selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
            )
            .filter(Post.id.in_(missing), Post.is_archived.is_(False))
            .all()
        )
        for p in rest:
            posts_map[p.id] = p

    profile = build_user_tag_profile(db, user_id)
    user_vec = build_user_vector(db, user_id)

    scored: list[tuple[Post, float, list[str]]] = []
    for pid, p in posts_map.items():
        # Extra multipliers for tag overlap and co-likes
        post_tags = {ph.hashtag.name for ph in p.hashtags}
        tag_overlap = len(post_tags & seed_tags)
        co_likes = co_likes_map.get(pid, 0)

        base, reasons = score_post(db, user_id, p, profile, user_vec)
        bonus = 1.5 * tag_overlap + 1.2 * math.log1p(co_likes)

        # Bonus for closeness to the seed post
        seed_sim = 0.0
        if seed_vec is not None and p.embedding is not None and p.embedding_dim:
            p_vec = deserialize(p.embedding, p.embedding_dim)
            if p_vec is not None:
                seed_sim = cosine_similarity(seed_vec, p_vec)
                bonus += 2.5 * seed_sim
                if seed_sim > 0.4:
                    reasons.append(f"Semantically close to the source (sim={seed_sim:.2f})")

        final = base + bonus

        if tag_overlap:
            reasons.append(f"Shares {tag_overlap} tag(s) with the source")
        if co_likes:
            reasons.append(f"Liked together with this by {co_likes} people")
        scored.append((p, final, reasons))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]


# ===== User recommendations =====

def recommend_users(
    db: Session, user_id: int, limit: int = 20
) -> list[tuple[User, float, int, list[str], list[str]]]:
    """
    Returns [(user, score, mutual_count, common_tags, reasons)]

    Candidate sources:
    1) Friends-of-friends: who is followed by people you follow
    2) Authors of posts whose tags overlap with your interest profile
    """
    profile = build_user_tag_profile(db, user_id)

    # Already followed + self + blocked → exclude
    my_following = {
        fid
        for (fid,) in db.query(Follow.following_id)
        .filter(Follow.follower_id == user_id, Follow.status == FollowStatus.accepted)
        .all()
    }
    blocked_pairs = db.query(Block).filter(
        or_(Block.blocker_id == user_id, Block.blocked_id == user_id)
    ).all()
    excluded = {user_id, *my_following}
    for b in blocked_pairs:
        excluded.add(b.blocker_id)
        excluded.add(b.blocked_id)

    # FoF: count how many of my follows also follow this user
    fof_rows = (
        db.query(Follow.following_id, func.count(Follow.id))
        .filter(
            Follow.follower_id.in_(my_following) if my_following else False,
            Follow.status == FollowStatus.accepted,
        )
        .group_by(Follow.following_id)
        .all()
    )
    fof_map: dict[int, int] = {uid: cnt for uid, cnt in fof_rows if uid not in excluded}

    # Authors of posts whose tags overlap with my profile
    interest_authors_map: dict[int, int] = {}
    if profile:
        rows = (
            db.query(Post.user_id, Hashtag.name)
            .join(PostHashtag, PostHashtag.post_id == Post.id)
            .join(Hashtag, Hashtag.id == PostHashtag.hashtag_id)
            .filter(
                Hashtag.name.in_(list(profile.keys())),
                Post.is_archived.is_(False),
                ~Post.user_id.in_(excluded),
            )
            .all()
        )
        # sum of profile weights over the author's tags
        for uid, tag in rows:
            interest_authors_map[uid] = interest_authors_map.get(uid, 0) + profile.get(tag, 0)

    candidate_ids = set(fof_map.keys()) | set(interest_authors_map.keys())
    if not candidate_ids:
        return []

    users = (
        db.query(User)
        .filter(
            User.id.in_(candidate_ids),
            User.is_active.is_(True),
        )
        .all()
    )

    out = []
    for u in users:
        mutual = fof_map.get(u.id, 0)
        interests = interest_authors_map.get(u.id, 0)
        score = 1.5 * math.log1p(mutual) + 0.4 * interests + (1.0 if u.is_verified else 0.0)

        # Which tags are shared
        common_tags_rows = (
            db.query(Hashtag.name, func.count(PostHashtag.id))
            .join(PostHashtag, PostHashtag.hashtag_id == Hashtag.id)
            .join(Post, Post.id == PostHashtag.post_id)
            .filter(
                Post.user_id == u.id,
                Hashtag.name.in_(list(profile.keys())) if profile else False,
            )
            .group_by(Hashtag.name)
            .order_by(func.count(PostHashtag.id).desc())
            .limit(3)
            .all()
        )
        common = [name for name, _ in common_tags_rows]

        reasons = []
        if mutual:
            reasons.append(f"Followed by {mutual} of the people you follow")
        if common:
            reasons.append(f"Shared interests: {', '.join('#' + t for t in common)}")
        if u.is_verified:
            reasons.append("Verified account")

        out.append((u, score, mutual, common, reasons))

    out.sort(key=lambda x: x[1], reverse=True)
    return out[:limit]
