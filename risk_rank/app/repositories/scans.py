"""ScanRun repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import ScanStatus
from app.models.scan import ScanRun


def create(db: Session, scan: ScanRun) -> ScanRun:
    db.add(scan)
    db.flush()
    return scan


def get(db: Session, scan_run_id: str) -> ScanRun | None:
    return db.get(ScanRun, scan_run_id)


def list_all(db: Session, *, limit: int = 100, offset: int = 0) -> list[ScanRun]:
    stmt = select(ScanRun).order_by(ScanRun.imported_at.desc()).limit(limit).offset(offset)
    return list(db.execute(stmt).scalars().all())


def update_status(db: Session, scan: ScanRun, status: ScanStatus) -> ScanRun:
    scan.status = status
    db.flush()
    return scan
