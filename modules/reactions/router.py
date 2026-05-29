from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models import ContentReactionType, User, get_db, NotificationType
from dependencies import get_current_user
from modules.reactions.schemas import (
    ReactionToggleIn,
    ReactionsList,
    ReactionEntry,
)
from modules.reactions.crud import (
    aggregate,
    list_reactions,
    my_reaction,
    set_reaction,
)
from modules.posts.crud import get_post
from modules.reels.crud import get_reel
from modules.notifications.crud import create_notification
from modules.websockets.events import push_notification_for


post_reactions = APIRouter(prefix="/posts/{post_id}/reactions", tags=["Reactions"])
reel_reactions = APIRouter(prefix="/reels/{reel_id}/reactions", tags=["Reactions"])


def _serialize(rows, user_id) -> ReactionsList:
    items = [ReactionEntry(emoji=r.emoji, user=u) for r, u in rows]
    by_emoji = aggregate(rows)
    my = next((r.emoji for r, u in rows if u.id == user_id), None)
    return ReactionsList(items=items, total=len(items), my_emoji=my, by_emoji=by_emoji)


@post_reactions.get("", response_model=ReactionsList)
def get_post_reactions(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    rows = list_reactions(db, ContentReactionType.post, post_id)
    return _serialize(rows, current_user.id)


@post_reactions.post("", response_model=ReactionsList)
async def react_post(
    post_id: int,
    data: ReactionToggleIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    prev = my_reaction(db, current_user.id, ContentReactionType.post, post_id)
    new = set_reaction(
        db, current_user.id, ContentReactionType.post, post_id, data.emoji
    )

    # Notify the author only if the reaction is new and the author isn't me
    if new and post.user_id != current_user.id and (not prev or prev.emoji != new.emoji):
        notif = create_notification(
            db,
            recipient_id=post.user_id,
            actor_id=current_user.id,
            type=NotificationType.like,
            target_id=post.id,
            target_type="post",
        )
        await push_notification_for(db, notif)

    rows = list_reactions(db, ContentReactionType.post, post_id)
    return _serialize(rows, current_user.id)


@reel_reactions.get("", response_model=ReactionsList)
def get_reel_reactions(
    reel_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    rows = list_reactions(db, ContentReactionType.reel, reel_id)
    return _serialize(rows, current_user.id)


@reel_reactions.post("", response_model=ReactionsList)
async def react_reel(
    reel_id: int,
    data: ReactionToggleIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")

    prev = my_reaction(db, current_user.id, ContentReactionType.reel, reel_id)
    new = set_reaction(
        db, current_user.id, ContentReactionType.reel, reel_id, data.emoji
    )

    if new and reel.user_id != current_user.id and (not prev or prev.emoji != new.emoji):
        notif = create_notification(
            db,
            recipient_id=reel.user_id,
            actor_id=current_user.id,
            type=NotificationType.reel_like,
            target_id=reel.id,
            target_type="reel",
        )
        await push_notification_for(db, notif)

    rows = list_reactions(db, ContentReactionType.reel, reel_id)
    return _serialize(rows, current_user.id)



# ===== Story reactions =====

from modules.stories.crud import get_story

story_reactions = APIRouter(prefix="/stories/{story_id}/reactions", tags=["Reactions"])


@story_reactions.get("", response_model=ReactionsList)
def get_story_reactions(
    story_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    story = get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    rows = list_reactions(db, ContentReactionType.story, story_id)
    return _serialize(rows, current_user.id)


@story_reactions.post("", response_model=ReactionsList)
async def react_story(
    story_id: int,
    data: ReactionToggleIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    story = get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    prev = my_reaction(db, current_user.id, ContentReactionType.story, story_id)
    new = set_reaction(
        db, current_user.id, ContentReactionType.story, story_id, data.emoji
    )

    # Notify the author if the reaction is new and the author isn't me
    if new and story.user_id != current_user.id and (not prev or prev.emoji != new.emoji):
        notif = create_notification(
            db,
            recipient_id=story.user_id,
            actor_id=current_user.id,
            type=NotificationType.like,
            target_id=story.id,
            target_type="story",
        )
        await push_notification_for(db, notif)

    rows = list_reactions(db, ContentReactionType.story, story_id)
    return _serialize(rows, current_user.id)
