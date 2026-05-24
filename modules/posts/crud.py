import re
from sqlalchemy.orm import Session, selectinload

from models import Post, Media, Hashtag, PostHashtag, Like, TargetType, Comment
from modules.ml.embeddings import encode_text, post_text, serialize


HASHTAG_RE = re.compile(r"#(\w{1,100})", flags=re.UNICODE)


def extract_hashtags(text: str | None) -> list[str]:
    if not text:
        return []
    seen = set()
    out: list[str] = []
    for tag in HASHTAG_RE.findall(text):
        lowered = tag.lower()
        if lowered not in seen:
            seen.add(lowered)
            out.append(lowered)
    return out


def _refresh_embedding(db: Session, post: Post, hashtag_names: list[str]) -> None:
    """Пересчитывает эмбеддинг поста."""
    text = post_text(post.caption, hashtag_names)
    vec = encode_text(text)
    post.embedding = serialize(vec)
    post.embedding_dim = int(vec.shape[0])


def get_or_create_hashtag(db: Session, name: str) -> Hashtag:
    tag = db.query(Hashtag).filter(Hashtag.name == name).first()
    if tag:
        return tag
    tag = Hashtag(name=name)
    db.add(tag)
    db.flush()
    return tag


def attach_hashtags(db: Session, post: Post, names: list[str]) -> None:
    db.query(PostHashtag).filter(PostHashtag.post_id == post.id).delete()
    for name in names:
        tag = get_or_create_hashtag(db, name)
        db.add(PostHashtag(post_id=post.id, hashtag_id=tag.id))


def create_post(
    db: Session,
    user_id: int,
    caption: str | None,
    location: str | None,
    comments_disabled: bool,
    hide_likes: bool,
    media_items: list[dict],
    is_draft: bool = False,
) -> Post:
    post = Post(
        user_id=user_id,
        caption=caption,
        location=location,
        comments_disabled=comments_disabled,
        hide_likes=hide_likes,
        is_draft=is_draft,
    )
    db.add(post)
    db.flush()

    for idx, item in enumerate(media_items):
        db.add(
            Media(
                post_id=post.id,
                url=item["url"],
                type=item.get("type", "image"),
                order=item.get("order", idx),
                width=item.get("width"),
                height=item.get("height"),
            )
        )

    tags = extract_hashtags(caption)
    attach_hashtags(db, post, tags)
    _refresh_embedding(db, post, tags)
    db.commit()
    db.refresh(post)
    return post


def get_post(db: Session, post_id: int) -> Post | None:
    return (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(Post.id == post_id)
        .first()
    )


def update_post(db: Session, post: Post, **fields) -> Post:
    caption_changed = False
    for key, value in fields.items():
        if value is not None:
            if key == "caption" and value != post.caption:
                caption_changed = True
            setattr(post, key, value)
    if caption_changed:
        tags = extract_hashtags(post.caption)
        attach_hashtags(db, post, tags)
        _refresh_embedding(db, post, tags)
    db.commit()
    db.refresh(post)
    return post


def delete_post(db: Session, post: Post) -> None:
    db.delete(post)
    db.commit()


def list_user_posts(db: Session, user_id: int, limit: int = 20, offset: int = 0, viewer_is_owner: bool = False):
    q = (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(Post.user_id == user_id, Post.is_archived.is_(False))
    )
    if not viewer_is_owner:
        q = q.filter(Post.is_draft.is_(False))
    # сначала закреплённые, потом по дате
    q = q.order_by(Post.is_pinned.desc(), Post.created_at.desc())
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def count_likes(db: Session, post_id: int) -> int:
    return (
        db.query(Like)
        .filter(Like.target_type == TargetType.post, Like.target_id == post_id)
        .count()
    )


def count_comments(db: Session, post_id: int) -> int:
    return db.query(Comment).filter(Comment.post_id == post_id).count()


def is_liked_by(db: Session, user_id: int, post_id: int) -> bool:
    return (
        db.query(Like)
        .filter(
            Like.user_id == user_id,
            Like.target_type == TargetType.post,
            Like.target_id == post_id,
        )
        .first()
        is not None
    )
