from sqlalchemy.orm import Session

from models import Report, ReportStatus, ReportTargetType, ReportReason


def create_report(
    db: Session,
    reporter_id: int,
    target_type: ReportTargetType,
    target_id: int,
    reason: ReportReason,
    note: str | None,
) -> Report:
    report = Report(
        reporter_id=reporter_id,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
        note=note,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def list_reports(
    db: Session,
    status: ReportStatus | None = None,
    limit: int = 50,
    offset: int = 0,
):
    q = db.query(Report).order_by(Report.created_at.desc())
    if status is not None:
        q = q.filter(Report.status == status)
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def get_report(db: Session, report_id: int) -> Report | None:
    return db.query(Report).filter(Report.id == report_id).first()


def update_status(db: Session, report: Report, status: ReportStatus) -> Report:
    report.status = status
    db.commit()
    db.refresh(report)
    return report
