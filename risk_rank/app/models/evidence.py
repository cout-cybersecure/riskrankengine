"""Evidence model — proof behind a finding or metric signal."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.enums import EvidenceType
from app.db.base import Base, UUIDMixin, enum_column, utcnow

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.metric_signal import MetricSignal


class Evidence(UUIDMixin, Base):
    __tablename__ = "evidence"

    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("findings.id", ondelete="CASCADE"), nullable=True, index=True
    )
    metric_signal_id: Mapped[str | None] = mapped_column(
        ForeignKey("metric_signals.id", ondelete="CASCADE"), nullable=True, index=True
    )
    evidence_type: Mapped[EvidenceType] = mapped_column(enum_column(EvidenceType))
    content: Mapped[str] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(String(256), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    finding: Mapped[Finding | None] = relationship(back_populates="evidence")
    metric_signal: Mapped[MetricSignal | None] = relationship(back_populates="evidence")
