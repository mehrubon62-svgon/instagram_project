from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from models import Base, engine
from config import MEDIA_DIR

from modules.users.router import router as users_router
from modules.follows.router import router as follows_router, user_follows_router
from modules.posts.router import router as posts_router, user_posts_router
from modules.media.router import router as media_router
from modules.comments.router import (
    router as comments_router,
    post_comments_router,
    reel_comments_router,
)
from modules.likes.router import (
    post_likes_router,
    comment_likes_router,
)
from modules.reactions.router import (
    post_reactions as post_reactions_router,
    reel_reactions as reel_reactions_router,
    story_reactions as story_reactions_router,
)
from modules.hashtags.router import router as hashtags_router
from modules.feed.router import router as feed_router
from modules.notifications.router import router as notifications_router
from modules.chats.router import router as chats_router
from modules.websockets.router import router as ws_router

# Большие фичи
from modules.stories.router import (
    router as stories_router,
    user_stories_router,
)
from modules.reels.router import router as reels_router, user_reels_router
from modules.saves.router import router as saves_router, post_save_router
from modules.blocks.router import router as blocks_router
from modules.reports.router import router as reports_router
from modules.explore.router import router as explore_router
from modules.archive.router import router as archive_router
from modules.photo_tags.router import router as photo_tags_router
from modules.mentions.router import router as mentions_router
from modules.recent_views.router import router as recent_views_router
from modules.recommendations.router import router as recommendations_router
from modules.close_friends.router import router as close_friends_router
from modules.push.router import router as push_router
from modules.admin.router import router as admin_router


# Создаём папку для медиа, если её ещё нет
Path(MEDIA_DIR).mkdir(parents=True, exist_ok=True)


app = FastAPI(
    title="Instagram Clone API",
    version="0.2.0",
    swagger_ui_parameters={
        "persistAuthorization": True,
        "tryItOutEnabled": True,
    },
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Core
app.include_router(users_router)
app.include_router(follows_router)
app.include_router(user_follows_router)
app.include_router(posts_router)
app.include_router(user_posts_router)
app.include_router(media_router)
app.include_router(comments_router)
app.include_router(post_comments_router)
app.include_router(reel_comments_router)
app.include_router(post_likes_router)
app.include_router(comment_likes_router)
app.include_router(post_reactions_router)
app.include_router(reel_reactions_router)
app.include_router(story_reactions_router)
app.include_router(hashtags_router)
app.include_router(feed_router)
app.include_router(notifications_router)
app.include_router(chats_router)
app.include_router(ws_router)

# Extended
app.include_router(stories_router)
app.include_router(user_stories_router)
app.include_router(reels_router)
app.include_router(user_reels_router)
app.include_router(saves_router)
app.include_router(post_save_router)
app.include_router(blocks_router)
app.include_router(reports_router)
app.include_router(explore_router)
app.include_router(archive_router)
app.include_router(photo_tags_router)
app.include_router(mentions_router)
app.include_router(recent_views_router)
app.include_router(recommendations_router)
app.include_router(close_friends_router)
app.include_router(push_router)
app.include_router(admin_router)


# Раздача загруженных файлов
app.mount("/media-files", StaticFiles(directory=MEDIA_DIR), name="media-files")


@app.get("/")
def root():
    return {
        "name": "Instagram Clone API",
        "version": "0.2.0",
        "docs": "/docs",
    }
