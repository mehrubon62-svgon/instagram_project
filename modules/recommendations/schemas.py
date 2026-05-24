from pydantic import BaseModel

from modules.posts.schemas import PostOut
from modules.users.schemas import UserPublic


class ScoredPost(BaseModel):
    post: PostOut
    score: float
    reasons: list[str] = []


class RecommendedPosts(BaseModel):
    items: list[ScoredPost]


class RecommendedUser(BaseModel):
    user: UserPublic
    score: float
    mutual_followers: int
    common_interests: list[str]
    reasons: list[str]


class RecommendedUsers(BaseModel):
    items: list[RecommendedUser]


class SimilarPosts(BaseModel):
    items: list[ScoredPost]
