"""Seed data — scalable seeder with realistic media.

Run:
    python seed_data.py                       # default (medium)
    python seed_data.py --reset               # drop DB and re-create via alembic
    python seed_data.py --scale small         # minimal for development
    python seed_data.py --scale medium        # ~100 users, ~1500 posts
    python seed_data.py --scale large         # ~500 users, ~8000 posts
    python seed_data.py --scale huge          # ~1000 users, ~20000 posts

Accounts after seeding:
    admin / demo1234
    user  / demo1234   — this user has hand-picked history
                         (likes on coffee/food/travel) so recommendations
                         work nicely.
"""
from __future__ import annotations

import argparse
import os
import random
import subprocess
import sys
from datetime import datetime, timedelta, timezone

try:
    from faker import Faker
except ImportError:
    print("⚠️  Install faker:  pip install faker")
    sys.exit(1)

from models import (
    Base,
    SessionLocal,
    engine,
    User,
    RoleEnum,
    Post,
    Media,
    Hashtag,
    PostHashtag,
    Like,
    Save,
    Collection,
    Comment,
    Follow,
    FollowStatus,
    RecentView,
    Story,
    StoryView,
    StoryAudience,
    Reel,
    Audio,
    Chat,
    ChatType,
    ChatRole,
    ChatParticipant,
    Message,
    MessageContentType,
    Notification,
    NotificationType,
    TargetType,
    MediaType,
)
from modules.users.crud import hash_password
from modules.posts.crud import _refresh_embedding, extract_hashtags

PASSWORD = "demo1234"


# =====================================================================
# Configuration scales
# =====================================================================

SCALES = {
    "small": {
        "users_per_theme": 3,
        "posts_per_user": (3, 6),
        "extra_likes_per_user": (8, 15),
        "comments_total": 60,
        "stories_total": 8,
        "reels_total": 8,
        "chats_total": 3,
        "user_focused_likes": (12, 8, 4),  # coffee, travel, fitness
    },
    "medium": {
        "users_per_theme": 12,
        "posts_per_user": (5, 25),
        "extra_likes_per_user": (15, 40),
        "comments_total": 1000,
        "stories_total": 50,
        "reels_total": 60,
        "chats_total": 20,
        "user_focused_likes": (25, 18, 10),
    },
    "large": {
        "users_per_theme": 70,
        "posts_per_user": (3, 30),
        "extra_likes_per_user": (10, 30),
        "comments_total": 8000,
        "stories_total": 200,
        "reels_total": 200,
        "chats_total": 80,
        "user_focused_likes": (40, 30, 20),
    },
    "huge": {
        "users_per_theme": 150,
        "posts_per_user": (3, 35),
        "extra_likes_per_user": (10, 25),
        "comments_total": 20_000,
        "stories_total": 500,
        "reels_total": 500,
        "chats_total": 200,
        "user_focused_likes": (50, 40, 30),
    },
}


# =====================================================================
# Themes (used both for users and post content)
# =====================================================================

THEMES = {
    "coffee": {
        "tags": [
            "coffee", "espresso", "latte", "cappuccino", "morning",
            "barista", "cafe", "caffeine", "specialty",
        ],
        "captions": [
            "Morning cappuccino on the terrace. Pure bliss {hashtags}",
            "Fresh espresso and a buttery croissant {hashtags}",
            "Cinnamon latte at my favorite spot {hashtags}",
            "Cold brew on a hot day {hashtags}",
            "Trying lavender raf for the first time — instant favorite {hashtags}",
            "Slow pour-over from Ethiopian beans {hashtags}",
            "Coffee makes Mondays bearable {hashtags}",
            "Flat white and laptop life {hashtags}",
            "Testing new beans from Colombia today {hashtags}",
            "Best view in the city paired with my morning brew {hashtags}",
            "Quick espresso shot before the meeting {hashtags}",
            "No morning is complete without a cappuccino {hashtags}",
        ],
    },
    "fitness": {
        "tags": [
            "fitness", "gym", "workout", "training", "running",
            "yoga", "crossfit", "cardio", "strength",
        ],
        "captions": [
            "Leg day done — three sets of squats {hashtags}",
            "10K morning run, feeling great {hashtags}",
            "Evening yoga to wind down {hashtags}",
            "Chest and back day {hashtags}",
            "30-minute HIIT — absolutely wrecked {hashtags}",
            "Stretching after a long run is a must {hashtags}",
            "Crossfit WOD on a Sunday morning {hashtags}",
            "50K bike ride through the hills {hashtags}",
            "New deadlift PR! 🔥 {hashtags}",
            "Morning cardio = fuel for the day {hashtags}",
            "Functional training with kettlebells {hashtags}",
        ],
    },
    "travel": {
        "tags": [
            "travel", "wanderlust", "adventure", "mountains", "ocean",
            "city", "trip", "explore", "vacation",
        ],
        "captions": [
            "Sunset over the ocean in Bali {hashtags}",
            "Swiss Alps in February {hashtags}",
            "Street food in Bangkok {hashtags}",
            "Lisbon, tram 28 {hashtags}",
            "Tibet — the roof of the world {hashtags}",
            "Northern lights in Norway {hashtags}",
            "Old town of Prague at night {hashtags}",
            "Barcelona — Gaudi and tapas {hashtags}",
            "Cherry blossom season in Japan {hashtags}",
            "Iceland fjords at sunset {hashtags}",
            "Ancient ruins in Peru {hashtags}",
        ],
    },
    "food": {
        "tags": ["food", "foodie", "homemade", "restaurant", "dinner", "dessert", "italian", "asian"],
        "captions": [
            "Homemade tiramisu with mascarpone and amaretto {hashtags}",
            "Fresh croissant straight from the oven {hashtags}",
            "Classic carbonara — no cream, just yolks {hashtags}",
            "Sourdough Neapolitan pizza {hashtags}",
            "Tonkotsu ramen with soft-boiled egg {hashtags}",
            "Salmon and avocado bowl {hashtags}",
            "New York cheesecake for tonight {hashtags}",
            "Pulled-pork burger {hashtags}",
            "Truffle butter ribeye {hashtags}",
            "Sashimi platter for dinner {hashtags}",
            "Bruschetta with tomato and basil {hashtags}",
        ],
    },
    "tech": {
        "tags": ["tech", "code", "programming", "ai", "ml", "design", "startup", "developer"],
        "captions": [
            "Shipped a pet project on FastAPI and Postgres {hashtags}",
            "Picked up Rust on the weekends {hashtags}",
            "New Macbook M4 — quick review {hashtags}",
            "AI agent on Claude Code writes better tests than me {hashtags}",
            "Vim or VSCode — the team is divided {hashtags}",
            "Deploying via Docker and k8s {hashtags}",
            "Built a Figma plugin in a weekend {hashtags}",
            "ML pipeline with sentence-transformers {hashtags}",
            "GraphQL vs REST — my take {hashtags}",
            "Microservices in Go {hashtags}",
        ],
    },
    "cars": {
        "tags": ["cars", "auto", "supercar", "tuning", "drift", "garage", "ev", "tesla"],
        "captions": [
            "Tesla Model 3 — one year review {hashtags}",
            "Test drive: new BMW M5 {hashtags}",
            "Restoring a vintage classic {hashtags}",
            "EV vs ICE — which one wins {hashtags}",
            "Switching to winter tires {hashtags}",
            "Porsche 911 on track day {hashtags}",
            "Drifting at the closed circuit {hashtags}",
        ],
    },
    "fashion": {
        "tags": ["fashion", "style", "ootd", "vintage", "streetwear", "minimal"],
        "captions": [
            "Today's fit: oversized and sneakers {hashtags}",
            "Vintage denim jacket from grandma's closet {hashtags}",
            "Minimal black and white {hashtags}",
            "Streetwear weekend look {hashtags}",
            "New loafers — obsessed {hashtags}",
        ],
    },
    "art": {
        "tags": ["art", "painting", "sketch", "watercolor", "design", "illustration"],
        "captions": [
            "Quick pencil sketch this morning {hashtags}",
            "Watercolor at my favorite cafe {hashtags}",
            "Digital illustration in progress {hashtags}",
            "Oil portrait at the gallery {hashtags}",
        ],
    },
}


# =====================================================================
# Media URLs
# =====================================================================

def avatar_url(username: str) -> str:
    """Pravatar — deterministic real photo avatars by seed string.

    Looks like real people instead of DiceBear cartoons.
    """
    return f"https://i.pravatar.cc/300?u={username}"


def post_photo_url(theme: str, seed: str | int) -> str:
    """Picsum — stable public service, unique image by seed."""
    return f"https://picsum.photos/seed/{theme}-{seed}/600/600"


def story_photo_url(theme: str, seed: str | int) -> str:
    return f"https://picsum.photos/seed/{theme}-story-{seed}/600/1000"


def reel_video_url(seed: str | int) -> str:
    """Mixkit public stock videos — real life clips, not cartoons."""
    pool = [
        "https://assets.mixkit.co/videos/4787/4787-360.mp4",
        "https://assets.mixkit.co/videos/2098/2098-360.mp4",
        "https://assets.mixkit.co/videos/4014/4014-360.mp4",
        "https://assets.mixkit.co/videos/1190/1190-360.mp4",
        "https://assets.mixkit.co/videos/8137/8137-360.mp4",
        "https://assets.mixkit.co/videos/50130/50130-360.mp4",
        "https://assets.mixkit.co/videos/51070/51070-360.mp4",
        "https://assets.mixkit.co/videos/9667/9667-360.mp4",
        "https://assets.mixkit.co/videos/7889/7889-360.mp4",
        "https://assets.mixkit.co/videos/21030/21030-360.mp4",
        "https://assets.mixkit.co/videos/8273/8273-360.mp4",
    ]
    idx = abs(hash(str(seed))) % len(pool)
    return pool[idx]


def reel_cover_url(seed: str | int) -> str:
    return f"https://picsum.photos/seed/reel-{seed}/600/1000"


# =====================================================================
# Helpers
# =====================================================================

def _now_minus(days: float) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


def reset_db():
    db_path = "instagram.db"
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"  removed {db_path}")
    print("  applying alembic migrations…")
    subprocess.check_call(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env={**os.environ, "PYTHONPATH": "."},
    )


# =====================================================================
# Steps
# =====================================================================

def create_users(db, scale, fake: Faker) -> dict[str, User]:
    print(f"\n>>> Creating users (per theme: {scale['users_per_theme']})…")
    by_username: dict[str, User] = {}

    # Admin
    admin = User(
        username="admin",
        email="admin@instaclone.local",
        hashed_password=hash_password(PASSWORD),
        full_name="Site Admin",
        role=RoleEnum.admin,
        is_verified=True,
        bio="Main admin. Investigating reports and banning spam.",
        avatar_url=avatar_url("admin"),
    )
    db.add(admin)
    by_username["admin"] = admin

    # Demo user
    demo = User(
        username="user",
        email="user@instaclone.local",
        hashed_password=hash_password(PASSWORD),
        full_name="Demo User",
        bio="Coffee, running and travel. Ping me!",
        avatar_url=avatar_url("user"),
    )
    db.add(demo)
    by_username["user"] = demo

    # Themed users via Faker (English only)
    used = {"admin", "user"}
    for theme_name in THEMES.keys():
        for _ in range(scale["users_per_theme"]):
            for _attempt in range(8):
                base = fake.user_name().lower().replace(".", "_")[:24]
                if base not in used and len(base) >= 3:
                    used.add(base)
                    break
            else:
                base = f"u{fake.random_int(1000, 99999)}"
                used.add(base)

            full_name = fake.name()
            bio = fake.sentence(nb_words=12).strip()[:200]
            verified = random.random() < 0.05
            private = random.random() < 0.08

            u = User(
                username=base,
                email=f"{base}@example.com",
                hashed_password=hash_password(PASSWORD),
                full_name=full_name,
                bio=bio,
                avatar_url=avatar_url(base),
                is_verified=verified,
                is_private=private,
                created_at=_now_minus(random.uniform(30, 730)),
            )
            db.add(u)
            by_username[base] = u
            u._theme = theme_name  # type: ignore[attr-defined]

    db.commit()
    for u in by_username.values():
        db.refresh(u)
    print(f"  created {len(by_username)} users")
    return by_username


def create_posts(db, users: dict[str, User], scale, fake: Faker) -> list[Post]:
    print("\n>>> Creating posts…")
    posts: list[Post] = []
    seed_counter = 0
    flush_every = 200

    themed_users = [u for u in users.values() if hasattr(u, "_theme")]

    for u in themed_users:
        theme = u._theme  # type: ignore[attr-defined]
        n_posts = random.randint(*scale["posts_per_user"])
        # Power-law: 5% top bloggers
        if random.random() < 0.05:
            n_posts = int(n_posts * random.uniform(2.0, 4.0))

        for _ in range(n_posts):
            seed_counter += 1
            tags = random.sample(THEMES[theme]["tags"], k=random.randint(2, 4))
            caption_tpl = random.choice(THEMES[theme]["captions"])
            caption = caption_tpl.format(hashtags=" ".join(f"#{t}" for t in tags))

            created = _now_minus(random.uniform(0.05, 90))

            p = Post(
                user_id=u.id,
                caption=caption,
                location=random.choice([None, None, None, fake.city()]),
                created_at=created,
                updated_at=created,
            )
            db.add(p)
            db.flush()

            n_media = random.choices([1, 2, 3], weights=[70, 20, 10])[0]
            for j in range(n_media):
                db.add(
                    Media(
                        post_id=p.id,
                        url=post_photo_url(theme, f"{p.id}-{j}"),
                        type=MediaType.image,
                        order=j,
                    )
                )

            attached_tags = extract_hashtags(caption)
            for t in attached_tags:
                tag = db.query(Hashtag).filter(Hashtag.name == t).first()
                if not tag:
                    tag = Hashtag(name=t)
                    db.add(tag)
                    db.flush()
                db.add(PostHashtag(post_id=p.id, hashtag_id=tag.id))
            _refresh_embedding(db, p, attached_tags)

            posts.append(p)

            if len(posts) % flush_every == 0:
                db.commit()
                print(f"  …{len(posts)} posts")

    db.commit()
    print(f"  created {len(posts)} posts total")
    return posts


def create_follows(db, users: dict[str, User], scale):
    print("\n>>> Creating follows…")
    demo = users["user"]
    all_users = [u for u in users.values() if u.username != "user" and u.role != RoleEnum.admin]

    created_pairs: set[tuple[int, int]] = set()

    def add(a: int, b: int) -> bool:
        if a == b or (a, b) in created_pairs:
            return False
        db.add(Follow(follower_id=a, following_id=b, status=FollowStatus.accepted))
        created_pairs.add((a, b))
        return True

    demo_targets_themes = {"coffee", "travel", "fitness"}
    demo_count = 0
    for u in all_users:
        theme = getattr(u, "_theme", None)
        if theme in demo_targets_themes and random.random() < 0.6:
            if add(demo.id, u.id):
                demo_count += 1
            if random.random() < 0.7:
                add(u.id, demo.id)
        elif theme and random.random() < 0.15:
            if add(demo.id, u.id):
                demo_count += 1

    target_extra = max(80, len(all_users) * 6)
    extra = 0
    attempts = 0
    while extra < target_extra and attempts < target_extra * 5:
        attempts += 1
        a, b = random.sample(all_users, 2)
        same_theme = (
            getattr(a, "_theme", None) and getattr(a, "_theme", None) == getattr(b, "_theme", None)
        )
        prob = 0.7 if same_theme else 0.3
        if random.random() < prob and add(a.id, b.id):
            extra += 1

    db.commit()
    print(f"  user follows: {demo_count}, extra follows: {extra}")


def create_interactions(db, users: dict[str, User], posts: list[Post], scale):
    print("\n>>> Creating likes / saves / comments / views…")
    demo = users["user"]
    all_users = list(users.values())

    posts_by_theme: dict[str, list[Post]] = {t: [] for t in THEMES}
    user_theme = {u.id: getattr(u, "_theme", None) for u in users.values()}
    for p in posts:
        t = user_theme.get(p.user_id)
        if t:
            posts_by_theme.setdefault(t, []).append(p)

    like_pairs: set[tuple[int, int]] = set()

    def add_like(user_id: int, post_id: int) -> bool:
        if (user_id, post_id) in like_pairs:
            return False
        like_pairs.add((user_id, post_id))
        db.add(Like(user_id=user_id, target_id=post_id, target_type=TargetType.post))
        return True

    coffee_n, travel_n, fitness_n = scale["user_focused_likes"]
    user_likes_count = 0

    def like_some(theme: str, n: int):
        nonlocal user_likes_count
        pool = posts_by_theme.get(theme, [])
        if not pool:
            return
        for p in random.sample(pool, min(len(pool), n)):
            if p.user_id != demo.id and add_like(demo.id, p.id):
                user_likes_count += 1

    like_some("coffee", coffee_n)
    like_some("travel", travel_n)
    like_some("fitness", fitness_n)

    save_pool = (posts_by_theme.get("coffee", []) + posts_by_theme.get("travel", []))[:50]
    for p in random.sample(save_pool, min(len(save_pool), 6)):
        if p.user_id != demo.id:
            db.add(Save(user_id=demo.id, post_id=p.id))

    coffee_pool = posts_by_theme.get("coffee", []) or posts
    demo_comments = [
        "Looks delicious!",
        "Adding this place to my list ☕",
        "Need to try this brew",
        "Coffee perfection",
        "Saving for the weekend",
    ]
    for p in random.sample(coffee_pool, min(5, len(coffee_pool))):
        if p.user_id != demo.id:
            db.add(Comment(user_id=demo.id, post_id=p.id, text=random.choice(demo_comments)))

    food_pool = posts_by_theme.get("food", [])
    rv_pairs: set[tuple[int, int]] = set()
    for p in random.sample(food_pool, min(len(food_pool), 25)):
        key = (demo.id, p.id)
        if key in rv_pairs:
            continue
        rv_pairs.add(key)
        db.add(RecentView(user_id=demo.id, post_id=p.id))
    db.commit()

    extra_likes = 0
    user_idx = 0
    for u in all_users:
        user_idx += 1
        if u.username == "admin":
            continue

        n = random.randint(*scale["extra_likes_per_user"])
        own_theme = getattr(u, "_theme", None)
        in_theme_n = int(n * 0.7) if own_theme else 0
        random_n = n - in_theme_n

        if own_theme and posts_by_theme.get(own_theme):
            pool = [p for p in posts_by_theme[own_theme] if p.user_id != u.id]
            for p in random.sample(pool, min(in_theme_n, len(pool))):
                if add_like(u.id, p.id):
                    extra_likes += 1

        random_pool = [p for p in posts if p.user_id != u.id]
        for p in random.sample(random_pool, min(random_n, len(random_pool))):
            if add_like(u.id, p.id):
                extra_likes += 1

        if user_idx % 50 == 0:
            db.commit()
            print(f"  …{extra_likes} likes (after {user_idx} users)")

    db.commit()

    comment_texts = [
        "Fire!", "Wow, so cool", "Where is this?", "Saving this for later",
        "I'll try this recipe", "Top content!", "🔥🔥🔥", "Awesome",
        "Such a vibe", "Stunning shot", "Want to try this", "My favorite topic",
        "Drop the location?", "This is amazing", "Thanks for the inspiration",
        "Keep it up!", "Beautiful 👏", "Unbelievable",
        "Mood", "Need this in my life",
        "This made my day", "Obsessed with this", "Goals 🙌",
        "Where did you get that?", "Recipe please!", "Adding to my bucket list",
        "Living for this", "Pure aesthetic", "I'm here for it",
        "How do you do this?", "10/10", "Insane shot",
        "Saved 📌", "On another level", "Pure art",
        "Tag me next time 😂", "Stop, this is too good",
        "I needed this today", "Iconic 🌟", "Whoa",
        "Same energy", "Take me there", "Looks unreal",
        "I could stare at this all day", "Can't get enough",
        "Drop the playlist 🎧", "Sending this to a friend",
        "This hits different", "Underrated post",
        "More of this please", "Big mood",
        "Gorgeous lighting", "What camera?", "Tutorial when?",
        "Adding to my saved 💾", "Dropped a like and a save",
        "Need details on this", "Inspirational ✨",
        "How is this real?", "Bro… 👏👏", "Actually stopped scrolling",
    ]
    comments_total = 0
    target = scale["comments_total"]
    while comments_total < target:
        u = random.choice(all_users)
        if u.username == "admin":
            continue
        p = random.choice(posts)
        if p.user_id == u.id:
            continue
        db.add(
            Comment(
                user_id=u.id,
                post_id=p.id,
                text=random.choice(comment_texts),
                created_at=_now_minus(random.uniform(0.05, 60)),
            )
        )
        comments_total += 1
        if comments_total % 1000 == 0:
            db.commit()
            print(f"  …{comments_total} comments")

    db.commit()
    print(f"  user likes: {user_likes_count}, extra likes: {extra_likes}, comments: {comments_total}")


def create_collection_seed(db, users: dict[str, User]):
    print("\n>>> Saved collection for demo user…")
    demo = users["user"]
    coll = Collection(user_id=demo.id, name="Favorites")
    db.add(coll)
    db.flush()
    saves = db.query(Save).filter(Save.user_id == demo.id).limit(4).all()
    for s in saves:
        s.collection_id = coll.id
    db.commit()
    print(f"  collection 'Favorites' with {len(saves)} saves")


def create_stories(db, users: dict[str, User], scale):
    print("\n>>> Creating stories…")
    candidates = [u for u in users.values() if u.username != "admin"]
    n_target = scale["stories_total"]
    n_authors = min(len(candidates), n_target // 2 + 1)
    authors = random.sample(candidates, n_authors)

    captions_pool = [None, None, "vibes", "good day", "morning", "✨", "today", "BTS", None]

    n = 0
    for u in authors:
        theme = getattr(u, "_theme", "lifestyle")
        for _ in range(random.randint(1, 3)):
            if n >= n_target:
                break
            audience = random.choices(
                [StoryAudience.public, StoryAudience.followers, StoryAudience.close_friends],
                weights=[70, 20, 10],
            )[0]
            s = Story(
                user_id=u.id,
                media_url=story_photo_url(theme, f"story-{u.id}-{n}"),
                type=MediaType.image,
                caption=random.choice(captions_pool),
                audience=audience,
                created_at=_now_minus(random.uniform(0.01, 0.9)),
                expires_at=datetime.now(timezone.utc) + timedelta(hours=random.uniform(1, 23)),
            )
            db.add(s)
            n += 1
        if n >= n_target:
            break
    db.commit()
    print(f"  created {n} stories")


def create_reels(db, users: dict[str, User], scale):
    print("\n>>> Creating audio + reels…")
    audios = []
    for title, artist in [
        ("Summer Lo-fi", "Beatcamp"),
        ("Workout Energy", "DJ Pulse"),
        ("Acoustic Coffee", "Indie Cafe"),
        ("Sunset Drive", "Synthwave Co"),
        ("Morning Run", "Cardio Beats"),
    ]:
        a = Audio(
            title=title,
            artist=artist,
            url=f"/audio/{title.lower().replace(' ', '_')}.mp3",
            duration=random.randint(15, 45),
        )
        db.add(a)
        audios.append(a)
    db.flush()

    reel_captions = [
        "30 seconds of my morning ☕",
        "Workout of the day #fitness",
        "Mini-vlog #travel",
        "Quick recipe #food",
        "BTS my morning",
        "Sunday vibes",
        "POV: Monday morning",
        "Try this trick",
    ]

    candidates = [u for u in users.values() if u.username not in ("admin", "user")]
    n_target = scale["reels_total"]
    n_authors = min(len(candidates), n_target)
    authors = random.sample(candidates, n_authors)

    n = 0
    for u in authors:
        if n >= n_target:
            break
        n_reels = random.randint(1, 3)
        for _ in range(n_reels):
            if n >= n_target:
                break
            r = Reel(
                user_id=u.id,
                video_url=reel_video_url(f"{u.id}-{n}"),
                cover_url=reel_cover_url(f"{u.id}-{n}"),
                caption=random.choice(reel_captions),
                audio_id=random.choice(audios).id,
                duration=random.randint(15, 60),
                views_count=random.randint(50, 50_000),
                created_at=_now_minus(random.uniform(0.05, 30)),
            )
            db.add(r)
            n += 1
    db.commit()
    print(f"  created {n} reels with {len(audios)} audio tracks")


def create_chats(db, users: dict[str, User], scale):
    print("\n>>> Creating chats and messages…")
    demo = users["user"]
    all_users = [u for u in users.values() if u.username not in ("admin", "user")]

    mutual = []
    for u in all_users:
        f1 = (
            db.query(Follow)
            .filter(
                Follow.follower_id == demo.id,
                Follow.following_id == u.id,
                Follow.status == FollowStatus.accepted,
            )
            .first()
        )
        f2 = (
            db.query(Follow)
            .filter(
                Follow.follower_id == u.id,
                Follow.following_id == demo.id,
                Follow.status == FollowStatus.accepted,
            )
            .first()
        )
        if f1 and f2:
            mutual.append(u)

    chats_target = min(scale["chats_total"], len(mutual))
    chosen = random.sample(mutual, chats_target) if mutual else []

    sample_dialogue = [
        "Hey!",
        "Hi, how's it going?",
        "Pretty good, sending you a pic",
        "Awesome!",
        "Are you free this evening?",
        "Wanna meet at the cafe downtown?",
        "Sounds good — 7?",
        "Yes, see you 👋",
    ]

    msg_count = 0
    for peer in chosen:
        chat = Chat(type=ChatType.direct)
        db.add(chat)
        db.flush()
        db.add(ChatParticipant(chat_id=chat.id, user_id=demo.id, role=ChatRole.member))
        db.add(ChatParticipant(chat_id=chat.id, user_id=peer.id, role=ChatRole.member))
        n_msgs = random.randint(3, len(sample_dialogue))
        for i in range(n_msgs):
            sender_id = peer.id if i % 2 == 0 else demo.id
            db.add(
                Message(
                    chat_id=chat.id,
                    sender_id=sender_id,
                    text=sample_dialogue[i],
                    content_type=MessageContentType.text,
                    is_read=random.random() < 0.6,
                    created_at=_now_minus(random.uniform(0.01, 7)),
                )
            )
            msg_count += 1
        chat.last_message_at = datetime.now(timezone.utc)

    if len(chosen) >= 2:
        members = chosen[:3]
        g = Chat(type=ChatType.group, name="Friends", owner_id=demo.id)
        db.add(g)
        db.flush()
        db.add(ChatParticipant(chat_id=g.id, user_id=demo.id, role=ChatRole.owner))
        for m in members:
            db.add(ChatParticipant(chat_id=g.id, user_id=m.id, role=ChatRole.member))
        for sender_id, text in [
            (demo.id, "Created the group"),
            (members[0].id, "Fire!"),
            (members[1].id, "Hey everyone 👋"),
        ]:
            db.add(
                Message(
                    chat_id=g.id,
                    sender_id=sender_id,
                    text=text,
                    content_type=MessageContentType.text,
                    created_at=_now_minus(random.uniform(0.01, 0.5)),
                )
            )
            msg_count += 1
        g.last_message_at = datetime.now(timezone.utc)

    db.commit()
    print(f"  created {len(chosen)} direct chats + 1 group, {msg_count} messages")


def create_notifications(db, users: dict[str, User], scale):
    print("\n>>> Creating notifications for demo user…")
    demo = users["user"]
    actors = [u for u in users.values() if u.username not in ("admin", "user")]
    types = [
        NotificationType.like,
        NotificationType.comment,
        NotificationType.follow,
        NotificationType.mention,
    ]
    n_target = min(60, len(actors) * 2)
    n = 0
    for _ in range(n_target):
        actor = random.choice(actors)
        db.add(
            Notification(
                recipient_id=demo.id,
                actor_id=actor.id,
                type=random.choice(types),
                target_id=random.randint(1, 50),
                target_type="post",
                is_read=random.random() < 0.5,
                created_at=_now_minus(random.uniform(0.01, 14)),
            )
        )
        n += 1
    db.commit()
    print(f"  created {n} notifications")


def recompute_counters(db):
    print("\n>>> Recomputing post counters…")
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
    print(f"  recomputed for {len(posts)} posts")


# =====================================================================
# Main
# =====================================================================

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="drop DB and apply migrations")
    parser.add_argument(
        "--scale",
        choices=list(SCALES.keys()),
        default="medium",
        help="data volume",
    )
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    args = parser.parse_args()

    if args.reset:
        print(">>> Reset DB")
        reset_db()

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if db.query(User).filter(User.username == "user").first():
            print("\n⚠️  user already exists — skipping seed.")
            print("   To re-seed, run with --reset")
            return

        random.seed(args.seed)
        fake = Faker(["en_US"])
        Faker.seed(args.seed)

        scale = SCALES[args.scale]
        print(f"\n=== SEEDING SCALE: {args.scale} ===")

        users = create_users(db, scale, fake)
        posts = create_posts(db, users, scale, fake)
        create_follows(db, users, scale)
        create_interactions(db, users, posts, scale)
        create_collection_seed(db, users)
        create_stories(db, users, scale)
        create_reels(db, users, scale)
        create_chats(db, users, scale)
        create_notifications(db, users, scale)
        recompute_counters(db)

        print("\n" + "=" * 60)
        print("✅ DONE")
        print("=" * 60)
        print(f"Admin:  username = admin   password = {PASSWORD}")
        print(f"User:   username = user    password = {PASSWORD}")
        print(f"Scale:  {args.scale}  ({scale['users_per_theme']} users per theme)")
        print()
        print("Run server:")
        print("  uvicorn main:app --reload")
        print()
        print("Frontend:")
        print("  cd frontend && npm run dev")
    finally:
        db.close()


if __name__ == "__main__":
    main()
