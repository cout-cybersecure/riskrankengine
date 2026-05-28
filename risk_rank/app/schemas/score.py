"""Pydantic schemas for scores and scoring I/O."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import ScoreBand, ScoreType


class ScoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    finding_id: str | None
    metric_signal_id: str | None
    score_type: ScoreType
    score_value: float = Field(ge=0.0, le=100.0)
    score_band: ScoreBand
    score_version: str
    factors: dict[str, float]
    explanation: str
    confidence: float = Field(ge=0.0, le=1.0)
    recommended_priority: int = Field(ge=1, le=5)
    created_at: datetime


class ScoringRunRequest(BaseModel):
    scan_run_id: str | None = None
    score_types: list[ScoreType] = Field(
        default_factory=lambda: [
            ScoreType.SECURITY_RISK,
            ScoreType.PERFORMANCE_IMPORTANCE,
            ScoreType.UNIFIED_PRIORITY,
        ]
    )


class ScoringRunCounts(BaseModel):
    security_scored: int = 0
    performance_scored: int = 0
    unified_scored: int = 0
    remediations_created: int = 0


class ScoringRunResponse(BaseModel):
    scan_run_id: str | None
    counts: ScoringRunCounts
    score_versions: dict[str, str]


class TopItem(BaseModel):
    """One row of the ranked top-items list."""

    score_id: str
    score_type: ScoreType
    score_value: float
    score_band: ScoreBand
    score_version: str
    recommended_priority: int
    confidence: float
    factors: dict[str, float]
    explanation: str

    # The thing being scored:
    item_kind: str  # "finding" or "metric_signal"
    item_id: str
    title: str
    asset_id: str
    asset_name: str
    source_tool: str | None = None
    extras: dict[str, Any] = Field(default_factory=dict)


class TopResponse(BaseModel):
    security_top: list[TopItem]
    performance_top: list[TopItem]
    unified_top: list[TopItem]
