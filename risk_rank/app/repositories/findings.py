"""Finding repository — list filters, severity counts, eager loads."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import (
    FindingStatus,
    FindingType,
    ScoreBand,
    ScoreType,
    SeverityLabel,
)
from app.models.finding import Finding
from app.models.score import Score


def create(db: Session, finding: Finding) -> Finding:
    db.add(finding)
    db.flush()
    return finding


def get(db: Session, finding_id: str) -> Finding | None:
    return db.get(Finding, finding_id)


def get_with_relations(db: Session, finding_id: str) -> Finding | None:
    stmt = (
        select(Finding)
        .where(Finding.id == finding_id)
        .options(
            selectinload(Finding.evidence),
            selectinload(Finding.scores),
            selectinload(Finding.remediations),
            selectinload(Finding.asset),
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def list_for_scan(db: Session, scan_run_id: str) -> list[Finding]:
    stmt = select(Finding).where(Finding.scan_run_id == scan_run_id)
    return list(db.execute(stmt).scalars().all())


def list_filtered(
    db: Session,
    *,
    finding_type: FindingType | None = None,
    severity_label: SeverityLabel | None = None,
    asset_id: str | None = None,
    status: FindingStatus | None = None,
    score_band: ScoreBand | None = None,
    source_tool: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Finding]:
    stmt = select(Finding)
    if finding_type is not None:
        stmt = stmt.where(Finding.finding_type == finding_type)
    if severity_label is not None:
        stmt = stmt.where(Finding.severity_label == severity_label)
    if asset_id is not None:
        stmt = stmt.where(Finding.asset_id == asset_id)
    if status is not None:
        stmt = stmt.where(Finding.status == status)
    if source_tool is not None:
        stmt = stmt.where(Finding.source_tool == source_tool)
    if score_band is not None:
        # Restrict to findings that have at least one score in the requested
        # band. We use the unified priority as the primary band when present,
        # else any score.
        subq = (
            select(Score.finding_id)
            .where(Score.score_band == score_band, Score.finding_id.isnot(None))
        )
        stmt = stmt.where(Finding.id.in_(subq))

    stmt = stmt.order_by(Finding.last_seen.desc()).limit(limit).offset(offset)
    return list(db.execute(stmt).scalars().all())


def count_by_severity(db: Session, scan_run_id: str | None = None) -> dict[str, int]:
    stmt = select(Finding.severity_label, func.count(Finding.id)).group_by(
        Finding.severity_label
    )
    if scan_run_id is not None:
        stmt = stmt.where(Finding.scan_run_id == scan_run_id)
    return {sev.value: count for sev, count in db.execute(stmt).all()}


def unscored_for_scan(
    db: Session, scan_run_id: str, score_type: ScoreType, score_version: str
) -> list[Finding]:
    """Findings in the scan with no Score of the given type+version yet."""
    scored_ids = select(Score.finding_id).where(
        Score.score_type == score_type,
        Score.score_version == score_version,
        Score.finding_id.isnot(None),
    )
    stmt = (
        select(Finding)
        .where(
            Finding.scan_run_id == scan_run_id,
            Finding.id.notin_(scored_ids),
        )
        .options(selectinload(Finding.asset))
    )
    return list(db.execute(stmt).scalars().all())
