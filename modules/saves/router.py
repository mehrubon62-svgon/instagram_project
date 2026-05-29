from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User
from dependencies import get_current_user
from modules.posts.crud import get_post
from modules.posts.schemas import PostList
from modules.posts.router import _serialize_post
from modules.saves.schemas import (
    CollectionCreate,
    CollectionUpdate,
    CollectionOut,
    SaveResponse,
    MoveToCollection,
)
from modules.saves.crud import (
    create_collection,
    get_collection,
    list_user_collections,
    update_collection,
    delete_collection,
    count_collection_saves,
    toggle_save,
    get_save,
    move_save,
    list_saved_posts,
)


# Collections and the user's saved-list
router = APIRouter(prefix="/saves", tags=["Saves"])

# /posts/{post_id}/save
post_save_router = APIRouter(prefix="/posts/{post_id}", tags=["Saves"])


def _serialize_collection(db: Session, coll) -> CollectionOut:
    return CollectionOut(
        id=coll.id,
        name=coll.name,
        cover_url=coll.cover_url,
        saves_count=count_collection_saves(db, coll.id),
        created_at=coll.created_at,
    )


# ---- Collections ----

@router.post("/collections", response_model=CollectionOut, status_code=201)
def create_collection_endpoint(
    data: CollectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    coll = create_collection(db, current_user.id, data.name, data.cover_url)
    return _serialize_collection(db, coll)


@router.get("/collections", response_model=list[CollectionOut])
def list_collections(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items = list_user_collections(db, current_user.id)
    return [_serialize_collection(db, c) for c in items]


@router.put("/collections/{collection_id}", response_model=CollectionOut)
def edit_collection(
    collection_id: int,
    data: CollectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    coll = get_collection(db, collection_id)
    if not coll or coll.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Collection not found")
    update_collection(db, coll, name=data.name, cover_url=data.cover_url)
    return _serialize_collection(db, coll)


@router.delete("/collections/{collection_id}")
def remove_collection(
    collection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    coll = get_collection(db, collection_id)
    if not coll or coll.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Collection not found")
    delete_collection(db, coll)
    return {"detail": "Collection deleted"}


# ---- Saves ----

@post_save_router.post("/save", response_model=SaveResponse)
def toggle_save_endpoint(
    post_id: int,
    collection_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if collection_id is not None:
        coll = get_collection(db, collection_id)
        if not coll or coll.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Collection not found")
    saved = toggle_save(db, current_user.id, post_id, collection_id)
    return SaveResponse(detail="Saved" if saved else "Unsaved", is_saved=saved)


@post_save_router.put("/save/collection")
def move(
    post_id: int,
    data: MoveToCollection,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    save = get_save(db, current_user.id, post_id)
    if not save:
        raise HTTPException(status_code=404, detail="Post is not saved")
    if data.collection_id is not None:
        coll = get_collection(db, data.collection_id)
        if not coll or coll.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Collection not found")
    move_save(db, save, data.collection_id)
    return {"detail": "Moved"}


@router.get("", response_model=PostList)
def my_saved(
    collection_id: int | None = None,
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if collection_id is not None:
        coll = get_collection(db, collection_id)
        if not coll or coll.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Collection not found")
    items, total = list_saved_posts(db, current_user.id, collection_id, limit, offset)
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )
