from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, FollowStatus, NotificationType
from dependencies import get_current_user
from modules.users.crud import get_user_by_id, get_follow
from modules.stories.schemas import (
    StoryCreate,
    StoryOut,
    StoryFeed,
    UserStoriesGroup,
    StoryViewer,
    StoryViewersList,
    HighlightCreate,
    HighlightUpdate,
    HighlightOut,
)
from modules.stories.crud import (
    create_story,
    get_story,
    is_active,
    list_user_active_stories,
    feed_stories,
    delete_story,
    add_story_view,
    is_viewed_by,
    count_views,
    list_viewers,
    create_highlight,
    get_highlight,
    update_highlight,
    delete_highlight,
    list_user_highlights,
)
from modules.notifications.crud import create_notification
from modules.websockets.events import push_notification_for


router = APIRouter(prefix="/stories", tags=["Stories"])

# Вложенные эндпоинты пользователя: /users/{user_id}/stories|highlights
user_stories_router = APIRouter(prefix="/users/{user_id}", tags=["Stories"])


def _serialize(db: Session, story, current_user_id: int) -> StoryOut:
    return StoryOut(
        id=story.id,
        user=story.user,
        media_url=story.media_url,
        type=story.type,
        caption=story.caption,
        audience=story.audience,
        created_at=story.created_at,
        expires_at=story.expires_at,
        views_count=count_views(db, story.id),
        is_viewed=is_viewed_by(db, story.id, current_user_id),
    )


def _can_view_story(db: Session, viewer: User, story) -> bool:
    """С учётом аудитории сторис: public / followers / close_friends."""
    from models import StoryAudience, CloseFriend

    if story.user_id == viewer.id:
        return True

    audience = story.audience or StoryAudience.public

    # Базовая проверка приватности аккаунта
    if story.user.is_private:
        f = get_follow(db, viewer.id, story.user_id)
        if not (f and f.status == FollowStatus.accepted):
            return False

    if audience == StoryAudience.public:
        return True
    if audience == StoryAudience.followers:
        f = get_follow(db, viewer.id, story.user_id)
        return bool(f and f.status == FollowStatus.accepted)
    if audience == StoryAudience.close_friends:
        cf = (
            db.query(CloseFriend)
            .filter(CloseFriend.owner_id == story.user_id, CloseFriend.friend_id == viewer.id)
            .first()
        )
        return cf is not None
    return False


# ---- Stories ----

@router.post("", response_model=StoryOut, status_code=201)
def create(
    data: StoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    story = create_story(
        db, current_user.id, data.media_url, data.type, data.caption, data.audience
    )
    story.user = current_user
    return _serialize(db, story, current_user.id)


@router.get("/feed", response_model=StoryFeed)
def feed(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    grouped = feed_stories(db, current_user.id)
    items = []
    for user, stories in grouped:
        sout = [_serialize(db, s, current_user.id) for s in stories]
        has_unviewed = any(not s.is_viewed for s in sout) and user.id != current_user.id
        items.append(UserStoriesGroup(user=user, stories=sout, has_unviewed=has_unviewed))
    # сначала с непросмотренными, потом свои/просмотренные
    items.sort(key=lambda g: (not g.has_unviewed, g.user.id == current_user.id))
    return StoryFeed(items=items)


@user_stories_router.get("/stories", response_model=list[StoryOut])
def by_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.is_private and user.id != current_user.id:
        f = get_follow(db, current_user.id, user.id)
        if not (f and f.status == FollowStatus.accepted):
            return []
    stories = list_user_active_stories(db, user.id)
    return [_serialize(db, s, current_user.id) for s in stories]


@router.get("/{story_id}", response_model=StoryOut)
def retrieve(
    story_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    story = get_story(db, story_id)
    if not story or not is_active(story):
        raise HTTPException(status_code=404, detail="Story not found or expired")
    if not _can_view_story(db, current_user, story):
        raise HTTPException(status_code=403, detail="Story is private")
    return _serialize(db, story, current_user.id)


@router.post("/{story_id}/view")
async def view(
    story_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    story = get_story(db, story_id)
    if not story or not is_active(story):
        raise HTTPException(status_code=404, detail="Story not found or expired")
    if not _can_view_story(db, current_user, story):
        raise HTTPException(status_code=403, detail="Story is private")

    if story.user_id == current_user.id:
        return {"detail": "Own story"}

    if add_story_view(db, story_id, current_user.id):
        notif = create_notification(
            db,
            recipient_id=story.user_id,
            actor_id=current_user.id,
            type=NotificationType.story_view,
            target_id=story.id,
            target_type="story",
        )
        await push_notification_for(db, notif)
    return {"detail": "Viewed"}


@router.get("/{story_id}/viewers", response_model=StoryViewersList)
def viewers(
    story_id: int,
    limit: int = Query(100, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    story = get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if story.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only author can see viewers")

    rows, total = list_viewers(db, story_id, limit, offset)
    return StoryViewersList(
        items=[StoryViewer(user=u, viewed_at=v) for u, v in rows],
        total=total,
    )


@router.delete("/{story_id}")
def remove(
    story_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    story = get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if story.user_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not your story")
    delete_story(db, story)
    return {"detail": "Story deleted"}


# ---- Highlights ----

def _serialize_highlight(db: Session, h, current_user_id: int) -> HighlightOut:
    return HighlightOut(
        id=h.id,
        title=h.title,
        cover_url=h.cover_url,
        stories=[_serialize(db, item.story, current_user_id) for item in h.items],
    )


@router.post("/highlights", response_model=HighlightOut, status_code=201)
def create_my_highlight(
    data: HighlightCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    h = create_highlight(
        db, current_user.id, data.title, data.cover_url, data.story_ids
    )
    return _serialize_highlight(db, h, current_user.id)


@user_stories_router.get("/highlights", response_model=list[HighlightOut])
def list_user_highlights_endpoint(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    items = list_user_highlights(db, user.id)
    return [_serialize_highlight(db, h, current_user.id) for h in items]


@router.put("/highlights/{highlight_id}", response_model=HighlightOut)
def edit_highlight(
    highlight_id: int,
    data: HighlightUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    h = get_highlight(db, highlight_id)
    if not h:
        raise HTTPException(status_code=404, detail="Highlight not found")
    if h.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your highlight")
    update_highlight(
        db, h, title=data.title, cover_url=data.cover_url, story_ids=data.story_ids
    )
    h = get_highlight(db, highlight_id)
    return _serialize_highlight(db, h, current_user.id)


@router.delete("/highlights/{highlight_id}")
def remove_highlight(
    highlight_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    h = get_highlight(db, highlight_id)
    if not h:
        raise HTTPException(status_code=404, detail="Highlight not found")
    if h.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your highlight")
    delete_highlight(db, h)
    return {"detail": "Highlight deleted"}
