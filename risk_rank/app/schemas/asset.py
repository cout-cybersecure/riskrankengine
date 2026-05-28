"""Pydantic schemas for assets."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from app.core.enums import AssetType, Environment

if TYPE_CHECKING:
    from app.schemas.finding import FindingRead
    from app.schemas.scan import MetricSignalRead
    from app.schemas.score import ScoreRead


class AssetCreate(BaseModel):
    """Create payload — used by ingest adapters and tests, not by HTTP routes."""

    name: str = Field(min_length=1, max_length=255)
    asset_type: AssetType = AssetType.UNKNOWN
    environment: Environment = Environment.UNKNOWN
    criticality: int = Field(default=3, ge=1, le=5)
    internet_exposed: bool = False
    business_function: str | None = None
    owner: str | None = None
    tags: list[str] = Field(default_factory=list)


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    asset_type: AssetType
    environment: Environment
    criticality: int
    internet_exposed: bool
    business_function: str | None
    owner: str | None
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class AssetDetail(AssetRead):
    findings: list[FindingRead] = Field(default_factory=list)
    metric_signals: list[MetricSignalRead] = Field(default_factory=list)
    latest_scores: list[ScoreRead] = Field(default_factory=list)


# Resolve forward refs at module load.
from app.schemas.finding import FindingRead  # noqa: E402
from app.schemas.scan import MetricSignalRead  # noqa: E402
from app.schemas.score import ScoreRead  # noqa: E402

AssetDetail.model_rebuild()


__all__ = ["AssetCreate", "AssetRead", "AssetDetail"]


# Silence unused-import lints (kept for runtime model_rebuild).
_ = AliasChoices
