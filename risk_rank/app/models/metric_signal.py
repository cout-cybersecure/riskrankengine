"""MetricSignal model — a performance, reliability, cost, or hardware signal."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.enums import MetricCategory, TrendDirection
from app.db.base import Base, UUIDMixin, enum_column

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.evidence import Evidence
    from app.models.remediation import Remediation
    from app.models.scan import ScanRun
    from app.models.score import Score


class MetricSignal(UUIDMixin, Base):
    __tablename__ = "metric_signals"

    asset_id: Mapped[str] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    scan_run_id: Mapped[str] = mapped_column(
        ForeignKey("scan_runs.id", ondelete="CASCADE"), index=True
    )

    metric_name: Mapped[str] = mapped_column(String(256))
    metric_category: Mapped[MetricCategory] = mapped_column(
        enum_column(MetricCategory), index=True
    )
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    window: Mapped[str | None] = mapped_column(String(64), nullable=True)
    percentile: Mapped[float | None] = mapped_column(Float, nullable=True)
    trend: Mapped[TrendDirection] = mapped_column(
        enum_column(TrendDirection), default=TrendDirection.UNKNOWN
    )
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    asset: Mapped[Asset] = relationship(back_populates="metric_signals")
    scan_run: Mapped[ScanRun] = relationship(back_populates="metric_signals")
    evidence: Mapped[list[Evidence]] = relationship(
        back_populates="metric_signal", cascade="all, delete-orphan"
    )
    scores: Mapped[list[Score]] = relationship(
        back_populates="metric_signal", cascade="all, delete-orphan"
    )
    remediations: Mapped[list[Remediation]] = relationship(
        back_populates="metric_signal", cascade="all, delete-orphan"
    )
