from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, ReportStatus
from dependencies import get_current_user, require_admin
from modules.reports.schemas import ReportCreate, ReportOut, ReportStatusUpdate
from modules.reports.crud import (
    create_report,
    list_reports,
    get_report,
    update_status,
)


router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post("", response_model=ReportOut, status_code=201)
def create(
    data: ReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = create_report(
        db,
        reporter_id=current_user.id,
        target_type=data.target_type,
        target_id=data.target_id,
        reason=data.reason,
        note=data.note,
    )
    return report


@router.get("", response_model=list[ReportOut])
def all_reports(
    status: ReportStatus | None = None,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    items, _ = list_reports(db, status, limit, offset)
    return items


@router.put("/{report_id}/status", response_model=ReportOut)
def change_status(
    report_id: int,
    data: ReportStatusUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    report = get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    update_status(db, report, data.status)
    return report
