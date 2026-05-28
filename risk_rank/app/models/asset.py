"""Asset model — a scored target (host, service, cloud resource, workload …)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.enums import AssetType, Environment
from app.db.base import Base, TimestampMixin, UUIDMixin, enum_column

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.metric_signal import MetricSignal


class Asset(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "assets"
    # Natural key used for idempotent re-imports of the same target.
    __table_args__ = (UniqueConstraint("name", "asset_type", name="uq_asset_name_type"),)

    name: Mapped[str] = mapped_column(String(255), index=True)
    asset_type: Mapped[AssetType] = mapped_column(enum_column(AssetType))
    environment: Mapped[Environment] = mapped_column(
        enum_column(Environment), default=Environment.UNKNOWN
    )
    criticality: Mapped[int] = mapped_column(Integer, default=3)
    internet_exposed: Mapped[bool] = mapped_column(Boolean, default=False)
    business_function: Mapped[str | None] = mapped_column(String(255), nullable=True)
    owner: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)

    findings: Mapped[list[Finding]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )
    metric_signals: Mapped[list[MetricSignal]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )
