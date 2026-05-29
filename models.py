from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Enum as SQLEnum,
    Boolean,
    DateTime,
    Text,
    LargeBinary,
    UniqueConstraint,
    Index,
    create_engine,
)
from sqlalchemy.orm import relationship, sessionmaker, DeclarativeBase
from datetime import datetime, timezone
import enum

from config import DATABASE_URL


engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ===== Enums =====

class RoleEnum(str, enum.Enum):
    user = "user"
    admin = "admin"


class GenderEnum(str, enum.Enum):
    male = "male"
    female = "female"
    other = "other"
    not_specified = "not_specified"


class MediaType(str, enum.Enum):
    image = "image"
    video = "video"


class MessageContentType(str, enum.Enum):
    text = "text"
    image = "image"
    video = "video"
    voice = "voice"
    file = "file"
    post = "post"
    reel = "reel"


class StoryAudience(str, enum.Enum):
    public = "public"
    followers = "followers"
    close_friends = "close_friends"


class ChatType(str, enum.Enum):
    direct = "direct"
    group = "group"


class ChatRole(str, enum.Enum):
    owner = "owner"
    admin = "admin"
    member = "member"


class FollowStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"


class TargetType(str, enum.Enum):
    post = "post"
    comment = "comment"


class NotificationType(str, enum.Enum):
    like = "like"
    comment = "comment"
    follow = "follow"
    follow_request = "follow_request"
    mention = "mention"
    message = "message"
    tag = "tag"
    story_view = "story_view"
    reel_like = "reel_like"


class ReportTargetType(str, enum.Enum):
    post = "post"
    comment = "comment"
    user = "user"
    story = "story"
    reel = "reel"


class ReportStatus(str, enum.Enum):
    open = "open"
    reviewing = "reviewing"
    resolved = "resolved"
    rejected = "rejected"


class ReportReason(str, enum.Enum):
    spam = "spam"
    nudity = "nudity"
    hate = "hate"
    violence = "violence"
    bullying = "bullying"
    scam = "scam"
    self_harm = "self_harm"
    other = "other"


def utcnow():
    return datetime.now(timezone.utc)


# ===== Users =====

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)

    full_name = Column(String(100), nullable=True)
    bio = Column(Text, nullable=True)
    avatar_url = Column(String(500), nullable=True)
    website = Column(String(255), nullable=True)
    phone = Column(String(30), nullable=True)
    gender = Column(SQLEnum(GenderEnum), default=GenderEnum.not_specified, nullable=False)

    is_private = Column(Boolean, default=False, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    role = Column(SQLEnum(RoleEnum), default=RoleEnum.user, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    posts = relationship("Post", back_populates="author", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="author", cascade="all, delete-orphan")
    likes = relationship("Like", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")

    following = relationship(
        "Follow",
        foreign_keys="Follow.follower_id",
        back_populates="follower",
        cascade="all, delete-orphan",
    )
    followers = relationship(
        "Follow",
        foreign_keys="Follow.following_id",
        back_populates="following",
        cascade="all, delete-orphan",
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(255), unique=True, nullable=False, index=True)
    revoked = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="refresh_tokens")


# ===== Follow =====

class Follow(Base):
    __tablename__ = "follows"
    __table_args__ = (
        UniqueConstraint("follower_id", "following_id", name="uq_follower_following"),
    )

    id = Column(Integer, primary_key=True, index=True)
    follower_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    following_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(SQLEnum(FollowStatus), default=FollowStatus.accepted, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    follower = relationship("User", foreign_keys=[follower_id], back_populates="following")
    following = relationship("User", foreign_keys=[following_id], back_populates="followers")


# ===== Posts =====

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    caption = Column(Text, nullable=True)
    location = Column(String(255), nullable=True)

    comments_disabled = Column(Boolean, default=False, nullable=False)
    hide_likes = Column(Boolean, default=False, nullable=False)
    is_archived = Column(Boolean, default=False, nullable=False)
    is_draft = Column(Boolean, default=False, nullable=False, index=True)
    is_pinned = Column(Boolean, default=False, nullable=False, index=True)

    # Repost: when is_repost is True, caption/location etc. are the quote text; the original is in repost_of_id
    is_repost = Column(Boolean, default=False, nullable=False)
    repost_of_id = Column(Integer, ForeignKey("posts.id", ondelete="SET NULL"), nullable=True, index=True)

    # Denormalized counters — updated by triggers in crud so the feed doesn't have to run COUNT(*)
    likes_count = Column(Integer, default=0, nullable=False)
    comments_count = Column(Integer, default=0, nullable=False)
    saves_count = Column(Integer, default=0, nullable=False)
    reposts_count = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # ML: caption + hashtags embedding (float32 in bytes). None if not yet computed.
    embedding = Column(LargeBinary, nullable=True)
    embedding_dim = Column(Integer, nullable=True)

    author = relationship("User", back_populates="posts")
    media = relationship("Media", back_populates="post", cascade="all, delete-orphan", order_by="Media.order")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")
    hashtags = relationship("PostHashtag", back_populates="post", cascade="all, delete-orphan")


class Media(Base):
    __tablename__ = "media"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(SQLEnum(MediaType), default=MediaType.image, nullable=False)
    url = Column(String(500), nullable=False)
    order = Column(Integer, default=0, nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    post = relationship("Post", back_populates="media")


# ===== Comments =====

class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=True, index=True)
    reel_id = Column(Integer, ForeignKey("reels.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True, index=True)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    post = relationship("Post", back_populates="comments")
    reel = relationship("Reel", foreign_keys=[reel_id])
    author = relationship("User", back_populates="comments")
    replies = relationship(
        "Comment",
        backref="parent",
        remote_side=[id],
        cascade="all, delete",
    )


# ===== Likes =====

class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (
        UniqueConstraint("user_id", "target_id", "target_type", name="uq_like_target"),
        Index("ix_likes_target", "target_type", "target_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_id = Column(Integer, nullable=False)
    target_type = Column(SQLEnum(TargetType), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="likes")


# ===== Hashtags =====

class Hashtag(Base):
    __tablename__ = "hashtags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    posts = relationship("PostHashtag", back_populates="hashtag", cascade="all, delete-orphan")


class PostHashtag(Base):
    __tablename__ = "post_hashtags"
    __table_args__ = (
        UniqueConstraint("post_id", "hashtag_id", name="uq_post_hashtag"),
    )

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    hashtag_id = Column(Integer, ForeignKey("hashtags.id", ondelete="CASCADE"), nullable=False, index=True)

    post = relationship("Post", back_populates="hashtags")
    hashtag = relationship("Hashtag", back_populates="posts")


# ===== Notifications =====

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    recipient_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(SQLEnum(NotificationType), nullable=False)
    target_id = Column(Integer, nullable=True)
    target_type = Column(String(30), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


# ===== Chats =====

class Chat(Base):
    """Chat: 1-on-1 (direct) or group."""

    __tablename__ = "chats"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(SQLEnum(ChatType), default=ChatType.direct, nullable=False, index=True)

    # Group chats only:
    name = Column(String(100), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_message_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    owner = relationship("User", foreign_keys=[owner_id])
    participants = relationship(
        "ChatParticipant",
        back_populates="chat",
        cascade="all, delete-orphan",
    )
    messages = relationship(
        "Message",
        back_populates="chat",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class ChatParticipant(Base):
    __tablename__ = "chat_participants"
    __table_args__ = (
        UniqueConstraint("chat_id", "user_id", name="uq_chat_participant"),
    )

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(SQLEnum(ChatRole), default=ChatRole.member, nullable=False)
    joined_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_read_message_id = Column(Integer, nullable=True)
    is_muted = Column(Boolean, default=False, nullable=False)

    chat = relationship("Chat", back_populates="participants")
    user = relationship("User")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    content_type = Column(SQLEnum(MessageContentType), default=MessageContentType.text, nullable=False)
    text = Column(Text, nullable=True)
    media_url = Column(String(500), nullable=True)
    file_name = Column(String(255), nullable=True)
    file_size = Column(Integer, nullable=True)
    voice_duration = Column(Integer, nullable=True)  # seconds

    # Share-to-chat: when content_type='post'/'reel', references the source
    shared_post_id = Column(Integer, ForeignKey("posts.id", ondelete="SET NULL"), nullable=True, index=True)
    shared_reel_id = Column(Integer, ForeignKey("reels.id", ondelete="SET NULL"), nullable=True, index=True)

    reply_to_id = Column(Integer, ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)

    is_read = Column(Boolean, default=False, nullable=False, index=True)
    is_deleted = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    chat = relationship("Chat", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_id])
    reply_to = relationship("Message", remote_side=[id])
    shared_post = relationship("Post", foreign_keys=[shared_post_id])
    shared_reel = relationship("Reel", foreign_keys=[shared_reel_id])



# ===== Stories =====

class Story(Base):
    __tablename__ = "stories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    media_url = Column(String(500), nullable=False)
    type = Column(SQLEnum(MediaType), default=MediaType.image, nullable=False)
    caption = Column(String(500), nullable=True)
    audience = Column(SQLEnum(StoryAudience), default=StoryAudience.public, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)

    user = relationship("User")
    views = relationship("StoryView", back_populates="story", cascade="all, delete-orphan")


class StoryView(Base):
    __tablename__ = "story_views"
    __table_args__ = (
        UniqueConstraint("story_id", "user_id", name="uq_story_view"),
    )

    id = Column(Integer, primary_key=True, index=True)
    story_id = Column(Integer, ForeignKey("stories.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    viewed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    story = relationship("Story", back_populates="views")
    user = relationship("User")


class Highlight(Base):
    """Stories pinned to the profile as highlights."""

    __tablename__ = "highlights"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(100), nullable=False)
    cover_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    items = relationship("HighlightItem", back_populates="highlight", cascade="all, delete-orphan")


class HighlightItem(Base):
    __tablename__ = "highlight_items"
    __table_args__ = (
        UniqueConstraint("highlight_id", "story_id", name="uq_highlight_story"),
    )

    id = Column(Integer, primary_key=True, index=True)
    highlight_id = Column(Integer, ForeignKey("highlights.id", ondelete="CASCADE"), nullable=False, index=True)
    story_id = Column(Integer, ForeignKey("stories.id", ondelete="CASCADE"), nullable=False, index=True)
    order = Column(Integer, default=0, nullable=False)

    highlight = relationship("Highlight", back_populates="items")
    story = relationship("Story")


# ===== Reels =====

class Audio(Base):
    __tablename__ = "audios"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    artist = Column(String(255), nullable=True)
    url = Column(String(500), nullable=False)
    duration = Column(Integer, nullable=True)  # in seconds
    original_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Reel(Base):
    __tablename__ = "reels"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    video_url = Column(String(500), nullable=False)
    cover_url = Column(String(500), nullable=True)
    caption = Column(Text, nullable=True)
    audio_id = Column(Integer, ForeignKey("audios.id", ondelete="SET NULL"), nullable=True)
    duration = Column(Integer, nullable=True)
    views_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    is_archived = Column(Boolean, default=False, nullable=False)

    user = relationship("User")
    audio = relationship("Audio")


# ===== Saves / Collections =====

class Collection(Base):
    __tablename__ = "collections"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_collection_per_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    cover_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    saves = relationship("Save", back_populates="collection")


class Save(Base):
    """A saved post bookmark. Can be placed into a collection or kept uncategorized."""

    __tablename__ = "saves"
    __table_args__ = (
        UniqueConstraint("user_id", "post_id", name="uq_save_user_post"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    collection_id = Column(
        Integer, ForeignKey("collections.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    collection = relationship("Collection", back_populates="saves")


# ===== Mentions =====

class Mention(Base):
    """@username inside a post caption or a comment text."""

    __tablename__ = "mentions"
    __table_args__ = (
        Index("ix_mention_source", "source_type", "source_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    source_type = Column(String(20), nullable=False)  # 'post' | 'comment'
    source_id = Column(Integer, nullable=False)
    mentioned_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


# ===== Photo tags =====

class PhotoTag(Base):
    """A user tag on a post photo with normalized 0..1 coordinates."""

    __tablename__ = "photo_tags"
    __table_args__ = (
        UniqueConstraint("media_id", "user_id", name="uq_phototag_media_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    media_id = Column(Integer, ForeignKey("media.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    x = Column(Integer, nullable=True)  # %, 0..100
    y = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


# ===== Blocks =====

class Block(Base):
    __tablename__ = "blocks"
    __table_args__ = (
        UniqueConstraint("blocker_id", "blocked_id", name="uq_block_pair"),
    )

    id = Column(Integer, primary_key=True, index=True)
    blocker_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    blocked_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


# ===== Reports =====

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    reporter_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_type = Column(SQLEnum(ReportTargetType), nullable=False, index=True)
    target_id = Column(Integer, nullable=False, index=True)
    reason = Column(SQLEnum(ReportReason), nullable=False)
    status = Column(SQLEnum(ReportStatus), default=ReportStatus.open, nullable=False, index=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


# ===== Message reactions =====

class MessageReaction(Base):
    __tablename__ = "message_reactions"
    __table_args__ = (
        UniqueConstraint("message_id", "user_id", "emoji", name="uq_msg_reaction"),
    )

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    emoji = Column(String(20), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


# ===== Recently viewed =====

class RecentView(Base):
    __tablename__ = "recent_views"
    __table_args__ = (
        UniqueConstraint("user_id", "post_id", name="uq_recent_user_post"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    viewed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)



# ===== Close friends =====

class CloseFriend(Base):
    """Personal 'close friends' list used for story audience."""

    __tablename__ = "close_friends"
    __table_args__ = (
        UniqueConstraint("owner_id", "friend_id", name="uq_close_friend_pair"),
    )

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    friend_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)



# ===== Web Push subscriptions =====

class PushSubscription(Base):
    """Web Push subscription. A user can have many devices."""

    __tablename__ = "push_subscriptions"
    __table_args__ = (
        UniqueConstraint("user_id", "endpoint", name="uq_push_user_endpoint"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    endpoint = Column(String(1024), nullable=False)
    p256dh = Column(String(255), nullable=False)
    auth = Column(String(255), nullable=False)
    user_agent = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_used_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)



# ===== Content reactions (post / reel) =====

class ContentReactionType(str, enum.Enum):
    post = "post"
    reel = "reel"
    story = "story"


class ContentReaction(Base):
    """Emoji reaction on a post or reel. One user → one reaction per target."""

    __tablename__ = "content_reactions"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "target_id", "target_type", name="uq_content_reaction"
        ),
        Index("ix_content_reactions_target", "target_type", "target_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_id = Column(Integer, nullable=False)
    target_type = Column(SQLEnum(ContentReactionType), nullable=False)
    emoji = Column(String(20), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
