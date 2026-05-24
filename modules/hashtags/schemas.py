from pydantic import BaseModel


class HashtagOut(BaseModel):
    id: int
    name: str
    posts_count: int

    class Config:
        from_attributes = True
