"""Score model — a scoring result with stored factor-level explainability."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.enums import ScoreBand, ScoreType
from app.db.base import Base, UUIDMixin, enum_column, utcnow

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.metric_signal import MetricSignal


class Score(UUIDMixin, Base):
    __tablename__ = "scores"

    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("findings.id", ondelete="CASCADE"), nullable=True, index=True
    )
    metric_signal_id: Mapped[str | None] = mapped_column(
        ForeignKey("metric_signals.id", ondelete="CASCADE"), nullable=True, index=True
    )
    score_type: Mapped[ScoreType] = mapped_column(enum_column(ScoreType), index=True)
    score_value: Mapped[float] = mapped_column(Float)
    score_band: Mapped[ScoreBand] = mapped_column(enum_column(ScoreBand), index=True)
    score_version: Mapped[str] = mapped_column(String(32))
    # Named factor sub-scores; the core of explainability.
    factors: Mapped[dict] = mapped_column(JSON, default=dict)
    explanation: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    recommended_priority: Mapped[int] = mapped_column(Integer, default=3)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    finding: Mapped[Finding | None] = relationship(back_populates="scores")
    metric_signal: Mapped[MetricSignal | None] = relationship(back_populates="scores")
