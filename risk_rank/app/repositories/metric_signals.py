"""Metric signal repository. Added beyond the original spec list because metric
signals need their own list/lookup queries — kept thin to mirror the other
repos."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import ScoreType
from app.models.metric_signal import MetricSignal
from app.models.score import Score


def create(db: Session, signal: MetricSignal) -> MetricSignal:
    db.add(signal)
    db.flush()
    return signal


def get(db: Session, signal_id: str) -> MetricSignal | None:
    return db.get(MetricSignal, signal_id)


def list_for_scan(db: Session, scan_run_id: str) -> list[MetricSignal]:
    stmt = select(MetricSignal).where(MetricSignal.scan_run_id == scan_run_id)
    return list(db.execute(stmt).scalars().all())


def unscored_for_scan(
    db: Session, scan_run_id: str, score_type: ScoreType, score_version: str
) -> list[MetricSignal]:
    scored_ids = select(Score.metric_signal_id).where(
        Score.score_type == score_type,
        Score.score_version == score_version,
        Score.metric_signal_id.isnot(None),
    )
    stmt = (
        select(MetricSignal)
        .where(
            MetricSignal.scan_run_id == scan_run_id,
            MetricSignal.id.notin_(scored_ids),
        )
        .options(selectinload(MetricSignal.asset))
    )
    return list(db.execute(stmt).scalars().all())
