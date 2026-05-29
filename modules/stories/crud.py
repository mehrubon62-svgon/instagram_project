from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from models import (
    Story,
    StoryView,
    Highlight,
    HighlightItem,
    Follow,
    FollowStatus,
    User,
    MediaType,
)


STORY_TTL_HOURS = 24


def create_story(
    db: Session,
    user_id: int,
    media_url: str,
    type: MediaType,
    caption: str | None,
    audience=None,
) -> Story:
    from models import StoryAudience

    now = datetime.now(timezone.utc)
    story = Story(
        user_id=user_id,
        media_url=media_url,
        type=type,
        caption=caption,
        audience=audience or StoryAudience.public,
        created_at=now,
        expires_at=now + timedelta(hours=STORY_TTL_HOURS),
    )
    db.add(story)
    db.commit()
    db.refresh(story)
    return story


def get_story(db: Session, story_id: int) -> Story | None:
    return (
        db.query(Story)
        .options(selectinload(Story.user))
        .filter(Story.id == story_id)
        .first()
    )


def is_active(story: Story) -> bool:
    expires = story.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    return expires > datetime.now(timezone.utc)


def list_user_active_stories(db: Session, user_id: int) -> list[Story]:
    return (
        db.query(Story)
        .filter(Story.user_id == user_id, Story.expires_at > datetime.now(timezone.utc))
        .order_by(Story.created_at.asc())
        .all()
    )


def feed_stories(db: Session, current_user_id: int) -> list[tuple[User, list[Story]]]:
    """Author's stories + every accepted-following user's, grouped by author."""
    following_ids = [
        f.following_id
        for f in db.query(Follow.following_id)
        .filter(
            Follow.follower_id == current_user_id, Follow.status == FollowStatus.accepted
        )
        .all()
    ]
    user_ids = list({current_user_id, *following_ids})

    stories = (
        db.query(Story)
        .options(selectinload(Story.user))
        .filter(
            Story.user_id.in_(user_ids),
            Story.expires_at > datetime.now(timezone.utc),
        )
        .order_by(Story.created_at.asc())
        .all()
    )
    grouped: dict[int, list[Story]] = {}
    user_map: dict[int, User] = {}
    for s in stories:
        grouped.setdefault(s.user_id, []).append(s)
        user_map[s.user_id] = s.user

    return [(user_map[uid], grouped[uid]) for uid in grouped.keys()]


def delete_story(db: Session, story: Story) -> None:
    db.delete(story)
    db.commit()


def add_story_view(db: Session, story_id: int, user_id: int) -> bool:
    """Returns True if the view was recorded for the first time."""
    existing = (
        db.query(StoryView)
        .filter(StoryView.story_id == story_id, StoryView.user_id == user_id)
        .first()
    )
    if existing:
        return False
    view = StoryView(story_id=story_id, user_id=user_id)
    db.add(view)
    db.commit()
    return True


def is_viewed_by(db: Session, story_id: int, user_id: int) -> bool:
    return (
        db.query(StoryView)
        .filter(StoryView.story_id == story_id, StoryView.user_id == user_id)
        .first()
        is not None
    )


def count_views(db: Session, story_id: int) -> int:
    return db.query(StoryView).filter(StoryView.story_id == story_id).count()


def list_viewers(db: Session, story_id: int, limit: int = 100, offset: int = 0):
    q = (
        db.query(User, StoryView.viewed_at)
        .join(StoryView, StoryView.user_id == User.id)
        .filter(StoryView.story_id == story_id)
        .order_by(StoryView.viewed_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


# ---- Highlights ----

def create_highlight(
    db: Session, user_id: int, title: str, cover_url: str | None, story_ids: list[int]
) -> Highlight:
    h = Highlight(user_id=user_id, title=title, cover_url=cover_url)
    db.add(h)
    db.flush()
    for order, sid in enumerate(story_ids):
        story = db.query(Story).filter(Story.id == sid, Story.user_id == user_id).first()
        if story:
            db.add(HighlightItem(highlight_id=h.id, story_id=sid, order=order))
    db.commit()
    db.refresh(h)
    return h


def get_highlight(db: Session, highlight_id: int) -> Highlight | None:
    return (
        db.query(Highlight)
        .options(
            selectinload(Highlight.items).selectinload(HighlightItem.story).selectinload(Story.user)
        )
        .filter(Highlight.id == highlight_id)
        .first()
    )


def update_highlight(
    db: Session,
    highlight: Highlight,
    title: str | None = None,
    cover_url: str | None = None,
    story_ids: list[int] | None = None,
) -> Highlight:
    if title is not None:
        highlight.title = title
    if cover_url is not None:
        highlight.cover_url = cover_url
    if story_ids is not None:
        db.query(HighlightItem).filter(HighlightItem.highlight_id == highlight.id).delete()
        for order, sid in enumerate(story_ids):
            story = (
                db.query(Story)
                .filter(Story.id == sid, Story.user_id == highlight.user_id)
                .first()
            )
            if story:
                db.add(HighlightItem(highlight_id=highlight.id, story_id=sid, order=order))
    db.commit()
    db.refresh(highlight)
    return highlight


def delete_highlight(db: Session, highlight: Highlight) -> None:
    db.delete(highlight)
    db.commit()


def list_user_highlights(db: Session, user_id: int) -> list[Highlight]:
    return (
        db.query(Highlight)
        .options(
            selectinload(Highlight.items).selectinload(HighlightItem.story).selectinload(Story.user)
        )
        .filter(Highlight.user_id == user_id)
        .order_by(Highlight.created_at.desc())
        .all()
    )
