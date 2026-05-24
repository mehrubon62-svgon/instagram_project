from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, FollowStatus
from dependencies import get_current_user, create_access_token
from modules.users.schemas import (
    UserCreate,
    UserLogin,
    UserMe,
    UserPublic,
    UserUpdate,
    UserProfileOut,
    UserStats,
    Token,
    RefreshRequest,
    PasswordChange,
)
from modules.users.crud import (
    get_user_by_username,
    get_user_by_email,
    get_user_by_id,
    create_user,
    verify_password,
    update_user,
    change_password,
    search_users,
    get_user_stats,
    get_follow,
    create_refresh_token,
    get_refresh_token,
    revoke_refresh_token,
    revoke_all_user_tokens,
)


router = APIRouter(prefix="/users", tags=["Users"])


# ---- Auth ----

@router.post("/register", response_model=Token, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    """
    Регистрация нового пользователя.
    Возвращает access + refresh токены сразу — можно копировать access_token
    в Authorize в Swagger.
    """
    if get_user_by_username(db, data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    if get_user_by_email(db, data.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    user = create_user(
        db,
        username=data.username,
        email=data.email,
        password=data.password,
        full_name=data.full_name,
    )
    access_token = create_access_token({"sub": str(user.id)})
    refresh = create_refresh_token(db, user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh.token,
        "token_type": "bearer",
    }


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = get_user_by_username(db, data.username)
    if not user:
        # позволим логиниться и по email
        user = get_user_by_email(db, data.username)

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User is inactive")

    access_token = create_access_token({"sub": str(user.id)})
    refresh = create_refresh_token(db, user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh.token,
        "token_type": "bearer",
    }


@router.post("/refresh", response_model=Token)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    rt = get_refresh_token(db, payload.refresh_token)
    if not rt or rt.revoked:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    expires_at = rt.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Refresh token expired")

    user = get_user_by_id(db, rt.user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    access_token = create_access_token({"sub": str(user.id)})
    return {
        "access_token": access_token,
        "refresh_token": rt.token,
        "token_type": "bearer",
    }


@router.post("/logout")
def logout(
    payload: RefreshRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    revoke_refresh_token(db, payload.refresh_token)
    return {"detail": "Logged out"}


@router.post("/logout-all")
def logout_all(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    revoke_all_user_tokens(db, user.id)
    return {"detail": "All sessions revoked"}


# ---- Me ----

@router.get("/me", response_model=UserMe)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserMe)
def edit_me(
    data: UserUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return update_user(db, user.id, **data.model_dump(exclude_unset=True))


@router.post("/me/change-password")
def change_my_password(
    data: PasswordChange,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_password(data.old_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    change_password(db, user, data.new_password)
    revoke_all_user_tokens(db, user.id)
    return {"detail": "Password changed. Please log in again."}


# ---- Public ----

@router.get("/search", response_model=list[UserPublic])
def search(
    q: str = Query(..., min_length=1, max_length=50),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return search_users(db, q)


@router.get("/{user_id}", response_model=UserProfileOut)
def get_user_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found")

    stats = get_user_stats(db, user.id)
    follow_status: str | None = None
    is_following = False
    if user.id != current_user.id:
        follow = get_follow(db, current_user.id, user.id)
        if follow:
            follow_status = follow.status.value
            is_following = follow.status == FollowStatus.accepted

    return UserProfileOut(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        bio=user.bio,
        is_private=user.is_private,
        is_verified=user.is_verified,
        stats=UserStats(**stats),
        is_following=is_following,
        follow_status=follow_status,
    )
