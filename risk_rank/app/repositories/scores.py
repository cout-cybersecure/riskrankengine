"""Score repository — persistence and top-N queries."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import ScoreBand, ScoreType
from app.models.finding import Finding
from app.models.metric_signal import MetricSignal
from app.models.score import Score


def create(db: Session, score: Score) -> Score:
    db.add(score)
    db.flush()
    return score


def list_for_finding(db: Session, finding_id: str) -> list[Score]:
    stmt = select(Score).where(Score.finding_id == finding_id).order_by(Score.created_at.desc())
    return list(db.execute(stmt).scalars().all())


def list_for_metric_signal(db: Session, metric_signal_id: str) -> list[Score]:
    stmt = (
        select(Score)
        .where(Score.metric_signal_id == metric_signal_id)
        .order_by(Score.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


def latest_for_finding(
    db: Session, finding_id: str, score_type: ScoreType
) -> Score | None:
    stmt = (
        select(Score)
        .where(Score.finding_id == finding_id, Score.score_type == score_type)
        .order_by(Score.created_at.desc())
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


def latest_for_metric_signal(
    db: Session, metric_signal_id: str, score_type: ScoreType
) -> Score | None:
    stmt = (
        select(Score)
        .where(
            Score.metric_signal_id == metric_signal_id,
            Score.score_type == score_type,
        )
        .order_by(Score.created_at.desc())
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


def top_by_type(
    db: Session,
    score_type: ScoreType,
    *,
    limit: int = 10,
    scan_run_id: str | None = None,
    band: ScoreBand | None = None,
) -> list[Score]:
    """Top-N scores of a given type, optionally restricted to one scan or band."""
    stmt = (
        select(Score)
        .where(Score.score_type == score_type)
        .options(
            selectinload(Score.finding).selectinload(Finding.asset),
            selectinload(Score.metric_signal).selectinload(MetricSignal.asset),
        )
        .order_by(Score.score_value.desc(), Score.created_at.desc())
        .limit(limit)
    )
    if band is not None:
        stmt = stmt.where(Score.score_band == band)
    if scan_run_id is not None:
        # Restrict via the parent finding or metric signal.
        finding_ids = select(Finding.id).where(Finding.scan_run_id == scan_run_id)
        metric_ids = select(MetricSignal.id).where(MetricSignal.scan_run_id == scan_run_id)
        stmt = stmt.where(
            (Score.finding_id.in_(finding_ids))
            | (Score.metric_signal_id.in_(metric_ids))
        )
    return list(db.execute(stmt).scalars().all())


def count_by_band(db: Session, scan_run_id: str | None = None) -> dict[str, int]:
    from sqlalchemy import func

    stmt = select(Score.score_band, func.count(Score.id)).group_by(Score.score_band)
    if scan_run_id is not None:
        finding_ids = select(Finding.id).where(Finding.scan_run_id == scan_run_id)
        metric_ids = select(MetricSignal.id).where(MetricSignal.scan_run_id == scan_run_id)
        stmt = stmt.where(
            (Score.finding_id.in_(finding_ids))
            | (Score.metric_signal_id.in_(metric_ids))
        )
    return {band.value: count for band, count in db.execute(stmt).all()}
