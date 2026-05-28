"""Finding model — a normalized issue or optimization opportunity."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.enums import FindingStatus, FindingType, SeverityLabel
from app.db.base import Base, UUIDMixin, enum_column, utcnow

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.evidence import Evidence
    from app.models.remediation import Remediation
    from app.models.scan import ScanRun
    from app.models.score import Score


class Finding(UUIDMixin, Base):
    __tablename__ = "findings"

    scan_run_id: Mapped[str] = mapped_column(
        ForeignKey("scan_runs.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[str] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )

    finding_type: Mapped[FindingType] = mapped_column(enum_column(FindingType), index=True)
    title: Mapped[str] = mapped_column(String(512))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    severity_label: Mapped[SeverityLabel] = mapped_column(
        enum_column(SeverityLabel), index=True
    )
    raw_severity: Mapped[str | None] = mapped_column(String(64), nullable=True)
    cve_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    cwe_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    control_refs: Mapped[list[str]] = mapped_column(JSON, default=list)
    source_tool: Mapped[str] = mapped_column(String(128), index=True)
    source_rule_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[FindingStatus] = mapped_column(
        enum_column(FindingStatus), default=FindingStatus.OPEN, index=True
    )
    # ``metadata`` is reserved on the declarative base, so the attribute is named
    # ``extra_metadata`` while the column keeps the spec name "metadata".
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    asset: Mapped[Asset] = relationship(back_populates="findings")
    scan_run: Mapped[ScanRun] = relationship(back_populates="findings")
    evidence: Mapped[list[Evidence]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    scores: Mapped[list[Score]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    remediations: Mapped[list[Remediation]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
