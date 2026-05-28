"""Remediation model — a recommended action for a finding or metric signal."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.enums import EstimatedEffort, RemediationType
from app.db.base import Base, UUIDMixin, enum_column

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.metric_signal import MetricSignal


class Remediation(UUIDMixin, Base):
    __tablename__ = "remediations"

    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("findings.id", ondelete="CASCADE"), nullable=True, index=True
    )
    metric_signal_id: Mapped[str | None] = mapped_column(
        ForeignKey("metric_signals.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(512))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    remediation_type: Mapped[RemediationType] = mapped_column(enum_column(RemediationType))
    estimated_effort: Mapped[EstimatedEffort] = mapped_column(
        enum_column(EstimatedEffort), default=EstimatedEffort.MEDIUM
    )
    # Expected risk/importance reduction, expressed as 0-100 points.
    risk_reduction: Mapped[float] = mapped_column(Float, default=0.0)
    priority: Mapped[int] = mapped_column(Integer, default=3)
    validation_method: Mapped[str | None] = mapped_column(Text, nullable=True)
    automation_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    finding: Mapped[Finding | None] = relationship(back_populates="remediations")
    metric_signal: Mapped[MetricSignal | None] = relationship(back_populates="remediations")
