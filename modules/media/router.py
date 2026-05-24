import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from models import User
from dependencies import get_current_user
from config import MEDIA_DIR
from modules.media.schemas import UploadResponse


ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/webm"}
ALLOWED_TYPES = ALLOWED_IMAGE_TYPES | ALLOWED_VIDEO_TYPES
MAX_SIZE_MB = 25


router = APIRouter(prefix="/media", tags=["Media"])


def _ensure_media_dir() -> Path:
    path = Path(MEDIA_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


@router.post("/upload", response_model=UploadResponse)
async def upload(
    file: UploadFile = File(...),
    _user: User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}",
        )

    content = await file.read()
    size = len(content)
    if size > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File exceeds {MAX_SIZE_MB} MB")

    media_dir = _ensure_media_dir()
    ext = os.path.splitext(file.filename or "")[1].lower() or ""
    unique_name = f"{uuid.uuid4().hex}{ext}"
    target = media_dir / unique_name
    with target.open("wb") as f:
        f.write(content)

    return UploadResponse(
        url=f"/media-files/{unique_name}",
        filename=unique_name,
        content_type=file.content_type,
        size=size,
    )
