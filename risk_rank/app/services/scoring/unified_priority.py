"""UnifiedPriorityScorer — combine security and performance into one ranking.

The two domains keep their own scores; this scorer produces a *third*,
side-by-side priority so reviewers can rank everything together without losing
the original security_risk / performance_importance numbers.

Formula::

    unified_priority =
      max(security_risk, performance_importance)
    + quick_win_bonus
    + business_impact_bonus
    + dependency_bonus
    - excessive_effort_penalty

then multiplied by a confidence factor of ``0.6 + 0.4 * confidence`` and
clamped to ``[0, 100]``.
"""

from __future__ import annotations

from app.core.enums import EstimatedEffort, ScoreType
from app.services.scoring.base import (
    AssetContext,
    ScoreResult,
    UnifiedInput,
    band_for_score,
    clamp,
    priority_for_band,
)

UNIFIED_SCORE_VERSION = "unified-1.0.0"

_EFFORT_PENALTY: dict[EstimatedEffort, float] = {
    EstimatedEffort.TRIVIAL: 0.0,
    EstimatedEffort.LOW: 0.0,
    EstimatedEffort.MEDIUM: 2.0,
    EstimatedEffort.HIGH: 8.0,
    EstimatedEffort.VERY_HIGH: 14.0,
}


class UnifiedPriorityScorer:
    """Combine security and performance scores into one ranked priority."""

    score_type: ScoreType = ScoreType.UNIFIED_PRIORITY
    score_version: str = UNIFIED_SCORE_VERSION

    def score(self, item: UnifiedInput, context: AssetContext) -> ScoreResult:
        sec = item.security_risk or 0.0
        perf = item.performance_importance or 0.0
        base = max(sec, perf)

        business_impact = (
            item.business_impact
            if item.business_impact is not None
            else clamp(context.criticality * 20.0)
        )

        quick_win_bonus = 8.0 if item.quick_win else 0.0
        business_impact_bonus = round(0.10 * business_impact, 2)  # up to +10
        dependency_bonus = 10.0 if item.blocks_others else 0.0
        effort_penalty = _EFFORT_PENALTY[item.remediation_effort]

        pre_confidence = (
            base + quick_win_bonus + business_impact_bonus + dependency_bonus - effort_penalty
        )
        confidence_multiplier = round(0.6 + 0.4 * clamp(item.confidence, 0.0, 1.0), 4)
        final = clamp(pre_confidence * confidence_multiplier)
        band = band_for_score(final)

        factors = {
            "security_component": round(sec, 2),
            "performance_component": round(perf, 2),
            "base_max": round(base, 2),
            "quick_win_bonus": quick_win_bonus,
            "business_impact_bonus": business_impact_bonus,
            "dependency_bonus": dependency_bonus,
            "excessive_effort_penalty": -effort_penalty,
            "confidence_multiplier": confidence_multiplier,
            "_pre_confidence": round(pre_confidence, 2),
        }

        explanation = (
            f"Unified priority for {item.item_kind}. "
            f"max(security={sec:.1f}, performance={perf:.1f})={base:.1f}; "
            f"bonuses: quick_win={quick_win_bonus:+.0f}, "
            f"business_impact={business_impact_bonus:+.1f}, "
            f"dependency={dependency_bonus:+.0f}; "
            f"effort_penalty={-effort_penalty:+.0f}; "
            f"confidence×{confidence_multiplier:.2f} → {final:.1f} ({band.value})."
        )

        return ScoreResult(
            score_type=self.score_type,
            score_version=self.score_version,
            score_value=round(final, 2),
            score_band=band,
            factors=factors,
            explanation=explanation,
            recommended_priority=priority_for_band(band),
            confidence=clamp(item.confidence, 0.0, 1.0),
        )
