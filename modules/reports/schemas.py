from datetime import datetime
from pydantic import BaseModel, Field

from models import ReportTargetType, ReportStatus, ReportReason


class ReportCreate(BaseModel):
    target_type: ReportTargetType
    target_id: int
    reason: ReportReason
    note: str | None = Field(default=None, max_length=1000)


class ReportOut(BaseModel):
    id: int
    reporter_id: int
    target_type: ReportTargetType
    target_id: int
    reason: ReportReason
    status: ReportStatus
    note: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class ReportStatusUpdate(BaseModel):
    status: ReportStatus
