"""PerformanceImportanceScorer — weighted, deterministic performance scoring.

Baseline formula::

    performance_importance =
      0.20 * user_impact
    + 0.15 * latency_severity
    + 0.15 * error_rate_severity
    + 0.15 * saturation
    + 0.10 * recurrence
    + 0.10 * trend
    + 0.05 * cost_impact
    + 0.05 * asset_criticality
    + 0.05 * capacity_headroom

A given metric signal contributes mostly to *one* of the severity factors
(latency / error_rate / saturation); irrelevant ones evaluate to 0 so they do
not inflate the score. Contextual factors (user_impact, recurrence, trend,
criticality, capacity_headroom, cost) always apply.

All sub-scores and intermediate ratios are recorded in
``ScoreResult.factors`` so the math is reproducible from the persisted record.
"""

from __future__ import annotations

from app.core.enums import (
    CapacityHeadroom,
    MetricCategory,
    Recurrence,
    ScoreType,
    TrendDirection,
    UserImpact,
)
from app.services.scoring.base import (
    AssetContext,
    PerformanceSignalInput,
    ScoreResult,
    band_for_score,
    clamp,
    derive_confidence,
    priority_for_band,
    weighted_sum,
)

PERFORMANCE_SCORE_VERSION = "perf-1.0.0"

_WEIGHTS: dict[str, float] = {
    "user_impact": 0.20,
    "latency_severity": 0.15,
    "error_rate_severity": 0.15,
    "saturation": 0.15,
    "recurrence": 0.10,
    "trend": 0.10,
    "cost_impact": 0.05,
    "asset_criticality": 0.05,
    "capacity_headroom": 0.05,
}

_USER_IMPACT: dict[UserImpact, float] = {
    UserImpact.USER_FACING: 100.0,
    UserImpact.INTERNAL_BATCH: 55.0,
    UserImpact.BACKGROUND_TASK: 30.0,
    UserImpact.UNKNOWN: 50.0,
}

_RECURRENCE: dict[Recurrence, float] = {
    Recurrence.ONE_TIME: 25.0,
    Recurrence.INTERMITTENT: 55.0,
    Recurrence.FREQUENT: 80.0,
    Recurrence.CONSTANT: 100.0,
    Recurrence.UNKNOWN: 50.0,
}

_TREND: dict[TrendDirection, float] = {
    TrendDirection.IMPROVING: 20.0,
    TrendDirection.STABLE: 50.0,
    TrendDirection.WORSENING: 90.0,
    TrendDirection.UNKNOWN: 50.0,
}

_HEADROOM: dict[CapacityHeadroom, float] = {
    CapacityHeadroom.HEALTHY: 20.0,
    CapacityHeadroom.CONSTRAINED: 65.0,
    CapacityHeadroom.EXHAUSTED: 95.0,
    CapacityHeadroom.UNKNOWN: 50.0,
}

_SATURATION_CATEGORIES: set[MetricCategory] = {
    MetricCategory.CPU,
    MetricCategory.MEMORY,
    MetricCategory.DISK_IO,
    MetricCategory.NETWORK,
    MetricCategory.GPU,
    MetricCategory.STORAGE_HEALTH,
}

_LATENCY_CATEGORIES: set[MetricCategory] = {
    MetricCategory.LATENCY,
    MetricCategory.DATABASE,
}


def _ratio_severity(ratio: float) -> float:
    """Map a value/threshold ratio to a 0-100 severity sub-score."""
    if ratio >= 2.0:
        return 100.0
    if ratio >= 1.5:
        return 85.0
    if ratio >= 1.2:
        return 70.0
    if ratio >= 1.0:
        return 55.0
    if ratio >= 0.8:
        return 35.0
    if ratio >= 0.5:
        return 20.0
    return 10.0


def _percent_severity(percent: float) -> float:
    """Map a 0-100 percent (error rate or utilization) to a severity sub-score."""
    p = clamp(percent)
    if p >= 95:
        return 100.0
    if p >= 85:
        return 90.0
    if p >= 75:
        return 75.0
    if p >= 60:
        return 55.0
    if p >= 40:
        return 30.0
    if p >= 20:
        return 15.0
    return 5.0


def _latency_severity(item: PerformanceSignalInput) -> float:
    if item.metric_category not in _LATENCY_CATEGORIES:
        return 0.0
    if item.threshold and item.threshold > 0:
        return _ratio_severity(item.value / item.threshold)
    return 30.0  # latency without a threshold: low-confidence mild concern


def _error_rate_severity(item: PerformanceSignalInput) -> float:
    if item.metric_category is not MetricCategory.ERROR_RATE:
        return 0.0
    if item.threshold and item.threshold > 0:
        return _ratio_severity(item.value / item.threshold)
    # Heuristic: value interpreted as a percent (e.g. 2.5 → 2.5%).
    return _percent_severity(item.value if item.value <= 100 else item.value / 10.0)


def _saturation_severity(item: PerformanceSignalInput) -> float:
    if item.metric_category not in _SATURATION_CATEGORIES:
        return 0.0
    percent = (
        item.saturation_percent
        if item.saturation_percent is not None
        else item.value
    )
    return _percent_severity(percent)


def _cost_impact(item: PerformanceSignalInput) -> float:
    """USD/month of waste → 0-100. $5000+ saturates to 100."""
    cost = item.cost_monthly
    if cost is None and item.metric_category is MetricCategory.COST:
        cost = item.value
    if cost is None or cost <= 0:
        return 0.0
    return clamp(cost / 50.0)


class PerformanceImportanceScorer:
    """Weighted, explainable performance importance scorer."""

    score_type: ScoreType = ScoreType.PERFORMANCE_IMPORTANCE
    score_version: str = PERFORMANCE_SCORE_VERSION

    def score(self, item: PerformanceSignalInput, context: AssetContext) -> ScoreResult:
        factors: dict[str, float] = {
            "user_impact": _USER_IMPACT[item.user_impact],
            "latency_severity": _latency_severity(item),
            "error_rate_severity": _error_rate_severity(item),
            "saturation": _saturation_severity(item),
            "recurrence": _RECURRENCE[item.recurrence],
            "trend": _TREND[item.trend],
            "cost_impact": _cost_impact(item),
            "asset_criticality": clamp(context.criticality * 20.0),
            "capacity_headroom": _HEADROOM[item.capacity_headroom],
        }
        baseline = weighted_sum(factors, _WEIGHTS)
        final = clamp(baseline)
        band = band_for_score(final)
        priority = priority_for_band(band)

        recorded = {**factors, "_baseline": round(baseline, 2)}

        unknown_count = sum(
            [
                item.user_impact is UserImpact.UNKNOWN,
                item.recurrence is Recurrence.UNKNOWN,
                item.trend is TrendDirection.UNKNOWN,
                item.capacity_headroom is CapacityHeadroom.UNKNOWN,
                item.threshold is None and item.metric_category in (
                    _LATENCY_CATEGORIES | {MetricCategory.ERROR_RATE}
                ),
            ]
        )
        confidence = derive_confidence(unknown_count)

        explanation = _build_explanation(item, context, factors, final)

        return ScoreResult(
            score_type=self.score_type,
            score_version=self.score_version,
            score_value=round(final, 2),
            score_band=band,
            factors={k: round(v, 2) for k, v in recorded.items()},
            explanation=explanation,
            recommended_priority=priority,
            confidence=confidence,
        )


def _build_explanation(
    item: PerformanceSignalInput,
    ctx: AssetContext,
    factors: dict[str, float],
    final: float,
) -> str:
    top = sorted(factors.items(), key=lambda kv: kv[1], reverse=True)[:3]
    top_str = ", ".join(f"{k}={v:.0f}" for k, v in top)
    threshold_str = (
        f" vs threshold {item.threshold}" if item.threshold is not None else ""
    )
    return (
        f"Metric '{item.metric_category.value}' value={item.value}{threshold_str}"
        f" on asset '{ctx.name}' (criticality={ctx.criticality},"
        f" user_impact={item.user_impact.value}, trend={item.trend.value}). "
        f"Top factors: {top_str}. Final {final:.1f} ({band_for_score(final).value})."
    )
