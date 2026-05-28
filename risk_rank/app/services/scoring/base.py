"""Scoring primitives shared by every scorer.

Scorers are pure functions of their inputs: no database access, no I/O, no
randomness. That keeps them unit-testable in isolation and guarantees the
"same input → same score" property the engine promises.

Every scorer returns a :class:`ScoreResult` that carries not just the final
0-100 value but the per-factor sub-scores, the human-readable explanation, the
recommended priority, the version string, and a confidence based on how many
qualitative inputs were ``unknown``. Routes never compute scores; they call
scorers and persist :class:`ScoreResult` records.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import (
    AssetType,
    BlastRadius,
    CapacityHeadroom,
    CompensatingControls,
    DataSensitivity,
    Environment,
    EstimatedEffort,
    ExploitMaturity,
    ExposureLevel,
    FindingType,
    MetricCategory,
    Recurrence,
    RemediationType,
    ScoreBand,
    ScoreType,
    SeverityLabel,
    TrendDirection,
    UserImpact,
)

# --- Constants ----------------------------------------------------------------

# Band thresholds. Inclusive lower bound; "critical" extends through 100.
BAND_THRESHOLDS: tuple[tuple[float, ScoreBand], ...] = (
    (75.0, ScoreBand.CRITICAL),
    (50.0, ScoreBand.HIGH),
    (25.0, ScoreBand.MEDIUM),
    (0.0, ScoreBand.LOW),
)

# Lower number = more urgent. Priorities are 1-4 to mirror the four bands.
_PRIORITY_FOR_BAND: dict[ScoreBand, int] = {
    ScoreBand.CRITICAL: 1,
    ScoreBand.HIGH: 2,
    ScoreBand.MEDIUM: 3,
    ScoreBand.LOW: 4,
}


# --- Helpers ------------------------------------------------------------------


def clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    """Clamp ``value`` into the inclusive ``[lo, hi]`` range."""
    return max(lo, min(hi, value))


def band_for_score(value: float) -> ScoreBand:
    """Map a 0-100 numeric score onto its discrete band."""
    v = clamp(value)
    for threshold, band in BAND_THRESHOLDS:
        if v >= threshold:
            return band
    return ScoreBand.LOW


def priority_for_band(band: ScoreBand) -> int:
    return _PRIORITY_FOR_BAND[band]


def weighted_sum(factors: dict[str, float], weights: dict[str, float]) -> float:
    """Weighted sum of named factor sub-scores."""
    return sum(factors[name] * weight for name, weight in weights.items())


def derive_confidence(unknown_count: int, *, step: float = 0.08, floor: float = 0.4) -> float:
    """Confidence falls deterministically with each unknown qualitative input."""
    return round(max(floor, 1.0 - step * unknown_count), 4)


# --- Inputs -------------------------------------------------------------------


class AssetContext(BaseModel):
    """Asset facts a scorer may need. Defaulting keeps scorers tolerant."""

    model_config = ConfigDict(extra="ignore")

    asset_id: str | None = None
    name: str = "unknown"
    asset_type: AssetType = AssetType.UNKNOWN
    environment: Environment = Environment.UNKNOWN
    criticality: int = Field(default=3, ge=1, le=5)
    internet_exposed: bool = False
    business_function: str | None = None
    # Optional asset-level sensitivity. Findings may override this.
    data_sensitivity: DataSensitivity = DataSensitivity.UNKNOWN


class SecurityFindingInput(BaseModel):
    """Everything the security scorer needs about a finding."""

    model_config = ConfigDict(extra="ignore")

    finding_id: str | None = None
    finding_type: FindingType
    severity_label: SeverityLabel = SeverityLabel.MEDIUM
    raw_severity: str | None = None  # may carry a CVSS number string e.g. "9.8"

    exploit_maturity: ExploitMaturity = ExploitMaturity.UNKNOWN
    # If None, scorer derives from asset.internet_exposed.
    exposure: ExposureLevel | None = None
    blast_radius: BlastRadius = BlastRadius.UNKNOWN
    data_sensitivity: DataSensitivity | None = None  # None ⇒ use asset value
    compensating_controls: CompensatingControls = CompensatingControls.UNKNOWN
    remediation_type: RemediationType | None = None


class PerformanceSignalInput(BaseModel):
    """Everything the performance scorer needs about a metric signal."""

    model_config = ConfigDict(extra="ignore")

    metric_signal_id: str | None = None
    metric_category: MetricCategory
    value: float
    threshold: float | None = None
    percentile: float | None = None
    unit: str | None = None

    trend: TrendDirection = TrendDirection.UNKNOWN
    user_impact: UserImpact = UserImpact.UNKNOWN
    recurrence: Recurrence = Recurrence.UNKNOWN
    capacity_headroom: CapacityHeadroom = CapacityHeadroom.UNKNOWN
    cost_monthly: float | None = None  # USD/month of waste or inefficient spend
    saturation_percent: float | None = None  # explicit utilization %, 0-100


class UnifiedInput(BaseModel):
    """Inputs for combining security and performance into one priority."""

    model_config = ConfigDict(extra="ignore")

    item_id: str | None = None
    item_kind: str = "finding"  # "finding" or "metric_signal", for explanations
    security_risk: float | None = None
    performance_importance: float | None = None
    remediation_effort: EstimatedEffort = EstimatedEffort.MEDIUM
    blocks_others: bool = False
    quick_win: bool = False
    business_impact: float | None = None  # 0-100; derived from criticality if None
    confidence: float = 1.0


# --- Result -------------------------------------------------------------------


class ScoreResult(BaseModel):
    """The persisted, explainable output of a scorer."""

    score_type: ScoreType
    score_version: str
    score_value: float = Field(ge=0.0, le=100.0)
    score_band: ScoreBand
    factors: dict[str, float]
    explanation: str
    recommended_priority: int = Field(ge=1, le=5)
    confidence: float = Field(ge=0.0, le=1.0)


# --- Engine interface ---------------------------------------------------------


@runtime_checkable
class ScoringEngine(Protocol):
    """Common interface every scorer implements."""

    score_type: ScoreType
    score_version: str

    def score(self, item: BaseModel, context: AssetContext) -> ScoreResult: ...
