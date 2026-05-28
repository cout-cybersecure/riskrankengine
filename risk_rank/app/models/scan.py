"""ScanRun model — one imported audit run from a source tool."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.enums import ScanStatus, ScanType
from app.db.base import Base, UUIDMixin, enum_column, utcnow

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.metric_signal import MetricSignal


class ScanRun(UUIDMixin, Base):
    __tablename__ = "scan_runs"

    source_tool: Mapped[str] = mapped_column(String(128), index=True)
    scan_type: Mapped[ScanType] = mapped_column(enum_column(ScanType))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    raw_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[ScanStatus] = mapped_column(
        enum_column(ScanStatus), default=ScanStatus.PENDING
    )

    findings: Mapped[list[Finding]] = relationship(
        back_populates="scan_run", cascade="all, delete-orphan"
    )
    metric_signals: Mapped[list[MetricSignal]] = relationship(
        back_populates="scan_run", cascade="all, delete-orphan"
    )
