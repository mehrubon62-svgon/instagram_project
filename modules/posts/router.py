from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from models import get_db, User, FollowStatus, Post
from dependencies import get_current_user
from modules.users.crud import get_user_by_id, get_follow
from modules.posts.schemas import (
    PostCreate,
    PostUpdate,
    PostOut,
    PostList,
    MediaOut,
)
from modules.posts.crud import (
    create_post,
    get_post,
    update_post,
    delete_post,
    list_user_posts,
    count_likes,
    count_comments,
    is_liked_by,
)
from modules.mentions.crud import process_mentions
from modules.media.router import _ensure_media_dir, ALLOWED_TYPES, MAX_SIZE_MB
from models import MediaType
import os
import uuid


router = APIRouter(prefix="/posts", tags=["Posts"])

# Nested — posts of a specific user
user_posts_router = APIRouter(prefix="/users/{user_id}", tags=["Posts"])


def _serialize_post(db: Session, post, current_user_id: int) -> PostOut:
    return PostOut(
        id=post.id,
        author=post.author,
        caption=post.caption,
        location=post.location,
        comments_disabled=post.comments_disabled,
        hide_likes=post.hide_likes,
        is_archived=post.is_archived,
        is_pinned=post.is_pinned,
        is_draft=post.is_draft,
        is_repost=post.is_repost,
        repost_of_id=post.repost_of_id,
        created_at=post.created_at,
        media=[MediaOut.model_validate(m) for m in post.media],
        hashtags=[ph.hashtag.name for ph in post.hashtags],
        likes_count=post.likes_count or 0,
        comments_count=post.comments_count or 0,
        saves_count=post.saves_count or 0,
        reposts_count=post.reposts_count or 0,
        is_liked=is_liked_by(db, current_user_id, post.id),
    )


def _can_view_post(db: Session, viewer: User, post) -> bool:
    """Access to a private account's post — only the author and approved followers."""
    if post.user_id == viewer.id:
        return True
    if not post.author.is_private:
        return True
    follow = get_follow(db, viewer.id, post.user_id)
    return bool(follow and follow.status == FollowStatus.accepted)


@router.post("", response_model=PostOut, status_code=201)
def create(
    data: PostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a post.

    media is just a list of URL strings:
        {"caption": "Morning coffee", "media": ["/img/1.jpg", "/img/2.jpg"]}

    Or objects, if you need size/type info:
        {"media": [{"url": "/v.mp4", "type": "video"}]}
    """
    if not data.media:
        raise HTTPException(status_code=400, detail="At least one media item is required")

    post = create_post(
        db,
        user_id=current_user.id,
        caption=data.caption,
        location=data.location,
        comments_disabled=data.comments_disabled,
        hide_likes=data.hide_likes,
        media_items=[m.model_dump() for m in data.media],
        is_draft=data.is_draft,
    )
    process_mentions(db, post.caption, "post", post.id, current_user.id)
    post = get_post(db, post.id)
    return _serialize_post(db, post, current_user.id)


@router.post("/upload", response_model=PostOut, status_code=201)
async def create_with_files(
    files: list[UploadFile] = File(..., description="1-10 files"),
    caption: str | None = Form(None),
    location: str | None = Form(None),
    comments_disabled: bool = Form(False),
    hide_likes: bool = Form(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a post and upload files in one request. Uploads files and creates the post.

    In Swagger you pick the files and fill in the caption — that's it.
    """
    if not files:
        raise HTTPException(status_code=400, detail="At least one file required")
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Up to 10 files per post")

    media_dir = _ensure_media_dir()
    media_items = []

    for order, f in enumerate(files):
        if f.content_type not in ALLOWED_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {f.content_type}",
            )
        content = await f.read()
        if len(content) > MAX_SIZE_MB * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"File exceeds {MAX_SIZE_MB} MB")

        ext = os.path.splitext(f.filename or "")[1].lower() or ""
        unique = f"{uuid.uuid4().hex}{ext}"
        with (media_dir / unique).open("wb") as out:
            out.write(content)

        media_items.append({
            "url": f"/media-files/{unique}",
            "type": "video" if (f.content_type or "").startswith("video/") else "image",
            "order": order,
        })

    post = create_post(
        db,
        user_id=current_user.id,
        caption=caption,
        location=location,
        comments_disabled=comments_disabled,
        hide_likes=hide_likes,
        media_items=media_items,
    )
    process_mentions(db, post.caption, "post", post.id, current_user.id)
    post = get_post(db, post.id)
    return _serialize_post(db, post, current_user.id)


@user_posts_router.get("/posts", response_model=PostList)
def list_by_user(
    user_id: int,
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_private and user.id != current_user.id:
        follow = get_follow(db, current_user.id, user.id)
        if not (follow and follow.status == FollowStatus.accepted):
            return PostList(items=[], total=0)

    items, total = list_user_posts(
        db,
        user.id,
        limit,
        offset,
        viewer_is_owner=(current_user.id == user.id),
    )
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )


@router.get("/{post_id}", response_model=PostOut)
def retrieve(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post or post.is_archived:
        raise HTTPException(status_code=404, detail="Post not found")
    if not _can_view_post(db, current_user, post):
        raise HTTPException(status_code=403, detail="This post is private")

    if post.user_id != current_user.id:
        from modules.recent_views.crud import track
        track(db, current_user.id, post.id)

    return _serialize_post(db, post, current_user.id)


@router.put("/{post_id}", response_model=PostOut)
def edit(
    post_id: int,
    data: PostUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your post")
    update_post(db, post, **data.model_dump(exclude_unset=True))
    post = get_post(db, post_id)
    return _serialize_post(db, post, current_user.id)


@router.delete("/{post_id}")
def remove(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.user_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not your post")
    delete_post(db, post)
    return {"detail": "Post deleted"}



# ===== Pinned =====

MAX_PINNED = 3


@router.post("/{post_id}/pin")
def pin_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Pin a post to your profile. Up to 3 pinned at a time."""
    post = get_post(db, post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.is_pinned:
        return {"detail": "Already pinned"}

    pinned_count = (
        db.query(Post)
        .filter(Post.user_id == current_user.id, Post.is_pinned.is_(True))
        .count()
    )
    if pinned_count >= MAX_PINNED:
        raise HTTPException(
            status_code=400,
            detail=f"You can pin up to {MAX_PINNED} posts. Unpin one first.",
        )

    post.is_pinned = True
    db.commit()
    return {"detail": "Pinned"}


@router.delete("/{post_id}/pin")
def unpin_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")
    post.is_pinned = False
    db.commit()
    return {"detail": "Unpinned"}


# ===== Drafts =====

@router.get("/drafts/me", response_model=PostList)
def my_drafts(
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Your draft posts. Only visible to the author."""
    from sqlalchemy.orm import selectinload
    from models import PostHashtag as _PH

    q = (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(_PH.hashtag),
        )
        .filter(Post.user_id == current_user.id, Post.is_draft.is_(True))
        .order_by(Post.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )


@router.post("/{post_id}/publish", response_model=PostOut)
def publish_draft(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Publish a draft."""
    post = get_post(db, post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")
    if not post.is_draft:
        raise HTTPException(status_code=400, detail="Post is not a draft")
    post.is_draft = False
    from datetime import datetime, timezone
    post.created_at = datetime.now(timezone.utc)
    db.commit()
    return _serialize_post(db, post, current_user.id)


# ===== Repost =====

@router.post("/{post_id}/repost", response_model=PostOut, status_code=201)
def repost(
    post_id: int,
    caption: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Repost someone else's post. You can add your own quote-caption."""
    original = get_post(db, post_id)
    if not original or original.is_archived or original.is_draft:
        raise HTTPException(status_code=404, detail="Post not found")
    if not _can_view_post(db, current_user, original):
        raise HTTPException(status_code=403, detail="Cannot repost private content")

    repost = Post(
        user_id=current_user.id,
        caption=caption,
        is_repost=True,
        repost_of_id=original.id,
    )
    db.add(repost)
    original.reposts_count = (original.reposts_count or 0) + 1
    db.commit()
    db.refresh(repost)

    repost = get_post(db, repost.id)
    return _serialize_post(db, repost, current_user.id)


# ===== Memories =====

@router.get("/memories/me", response_model=PostList)
def memories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Your posts from exactly 1 / 2 / 3 years ago on the current date (±1 day)."""
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import or_, and_

    now = datetime.now(timezone.utc)
    items = []
    for years in (1, 2, 3):
        target = now.replace(year=now.year - years)
        start = target - timedelta(days=1)
        end = target + timedelta(days=1)
        rows = (
            db.query(Post)
            .filter(
                Post.user_id == current_user.id,
                Post.is_archived.is_(False),
                Post.is_draft.is_(False),
                Post.created_at >= start,
                Post.created_at <= end,
            )
            .all()
        )
        items.extend(rows)

    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=len(items),
    )



@user_posts_router.get("/reposts", response_model=PostList)
def list_user_reposts(
    user_id: int,
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reposts of a specific user."""
    from sqlalchemy.orm import selectinload
    from models import PostHashtag as _PH

    user = get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_private and user.id != current_user.id:
        f = get_follow(db, current_user.id, user.id)
        if not (f and f.status == FollowStatus.accepted):
            return PostList(items=[], total=0)

    q = (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(_PH.hashtag),
        )
        .filter(
            Post.user_id == user_id,
            Post.is_repost.is_(True),
            Post.is_archived.is_(False),
            Post.is_draft.is_(False),
        )
        .order_by(Post.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )



from pydantic import BaseModel as _PostBaseModel


class ReplaceMediaIn(_PostBaseModel):
    media: list[str]


@router.put("/{post_id}/media", response_model=PostOut)
def replace_media(
    post_id: int,
    data: ReplaceMediaIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Replace a post's media with new URLs."""
    from models import Media as _Media

    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your post")
    if not data.media:
        raise HTTPException(status_code=400, detail="At least one media is required")
    if len(data.media) > 10:
        raise HTTPException(status_code=400, detail="Up to 10 media items")

    # Remove old media
    db.query(_Media).filter(_Media.post_id == post.id).delete()
    # Add new media
    for i, url in enumerate(data.media):
        db.add(
            _Media(
                post_id=post.id,
                url=url,
                type="video"
                if any(url.lower().endswith(ext) for ext in (".mp4", ".mov", ".webm"))
                else "image",
                order=i,
            )
        )
    db.commit()

    post = get_post(db, post.id)
    return _serialize_post(db, post, current_user.id)
