"""SecurityRiskScorer — transparent, deterministic security risk scoring.

The scorer computes a baseline weighted score from eight factors and then
applies up to three priority adjustments. Every contribution is recorded in the
returned :class:`ScoreResult.factors` dictionary so reviewers can audit how a
number was reached.

Baseline formula::

    security_risk =
      0.20 * base_severity
    + 0.20 * exploit_maturity
    + 0.15 * exposure
    + 0.15 * asset_criticality
    + 0.10 * blast_radius
    + 0.10 * data_sensitivity
    + 0.05 * remediation_urgency
    + 0.05 * control_gap

The score is then adjusted::

    + quick_fix_bonus   if remediation is simple AND baseline is high
    - defer_penalty     if asset is non-production AND low criticality
    + escalation_bonus  if known exploitation AND internet-facing

and clamped to ``[0, 100]``. The version string is bumped whenever the formula
or any mapping changes; older scores keep their original ``score_version``.
"""

from __future__ import annotations

from app.core.enums import (
    BlastRadius,
    CompensatingControls,
    DataSensitivity,
    Environment,
    ExploitMaturity,
    ExposureLevel,
    RemediationType,
    ScoreType,
    SeverityLabel,
)
from app.services.scoring.base import (
    AssetContext,
    ScoreResult,
    SecurityFindingInput,
    band_for_score,
    clamp,
    derive_confidence,
    priority_for_band,
    weighted_sum,
)

SECURITY_SCORE_VERSION = "sec-1.0.0"

# Factor weights — must sum to 1.0.
_WEIGHTS: dict[str, float] = {
    "base_severity": 0.20,
    "exploit_maturity": 0.20,
    "exposure": 0.15,
    "asset_criticality": 0.15,
    "blast_radius": 0.10,
    "data_sensitivity": 0.10,
    "remediation_urgency": 0.05,
    "control_gap": 0.05,
}

_SEVERITY_BASE: dict[SeverityLabel, float] = {
    SeverityLabel.INFO: 10.0,
    SeverityLabel.LOW: 25.0,
    SeverityLabel.MEDIUM: 50.0,
    SeverityLabel.HIGH: 75.0,
    SeverityLabel.CRITICAL: 95.0,
}

_EXPLOIT: dict[ExploitMaturity, float] = {
    ExploitMaturity.KNOWN_EXPLOITED: 100.0,
    ExploitMaturity.PUBLIC_EXPLOIT: 80.0,
    ExploitMaturity.PROOF_OF_CONCEPT: 55.0,
    ExploitMaturity.THEORETICAL: 30.0,
    ExploitMaturity.UNKNOWN: 40.0,
}

_EXPOSURE: dict[ExposureLevel, float] = {
    ExposureLevel.INTERNET_FACING: 100.0,
    ExposureLevel.INTERNAL_REACHABLE: 60.0,
    ExposureLevel.ISOLATED: 20.0,
    ExposureLevel.UNKNOWN: 50.0,
}

_BLAST: dict[BlastRadius, float] = {
    BlastRadius.LOW: 25.0,
    BlastRadius.MEDIUM: 55.0,
    BlastRadius.HIGH: 85.0,
    BlastRadius.UNKNOWN: 50.0,
}

_DATA: dict[DataSensitivity, float] = {
    DataSensitivity.PUBLIC: 20.0,
    DataSensitivity.INTERNAL: 45.0,
    DataSensitivity.CONFIDENTIAL: 75.0,
    DataSensitivity.REGULATED: 95.0,
    DataSensitivity.UNKNOWN: 50.0,
}

_REMEDIATION_URGENCY: dict[RemediationType | None, float] = {
    RemediationType.PATCH: 70.0,
    RemediationType.CONFIGURATION_CHANGE: 55.0,
    RemediationType.ACCESS_CONTROL_CHANGE: 60.0,
    RemediationType.NETWORK_CHANGE: 60.0,
    RemediationType.ARCHITECTURE_CHANGE: 90.0,
    RemediationType.MIGRATION: 85.0,
    RemediationType.CODE_CHANGE: 60.0,
    RemediationType.DEPENDENCY_UPDATE: 65.0,
    RemediationType.SCALING_CHANGE: 55.0,
    RemediationType.MONITORING_CHANGE: 50.0,
    RemediationType.HARDWARE_UPGRADE: 70.0,
    RemediationType.INVESTIGATION: 40.0,
    None: 50.0,
}

# ``compensating_controls`` describes the *strength* of mitigation; the score
# uses the inverse — ``control_gap`` — so weaker controls add risk.
_CONTROL_GAP: dict[CompensatingControls, float] = {
    CompensatingControls.STRONG: 15.0,
    CompensatingControls.PARTIAL: 50.0,
    CompensatingControls.WEAK: 85.0,
    CompensatingControls.UNKNOWN: 60.0,
}

# Remediation types considered "simple enough" for the quick-fix bonus.
_SIMPLE_REMEDIATIONS: set[RemediationType] = {
    RemediationType.PATCH,
    RemediationType.CONFIGURATION_CHANGE,
    RemediationType.DEPENDENCY_UPDATE,
    RemediationType.ACCESS_CONTROL_CHANGE,
}


def _base_severity(item: SecurityFindingInput) -> float:
    """Prefer a CVSS number in ``raw_severity``, else fall back to the label."""
    if item.raw_severity:
        try:
            cvss = float(item.raw_severity)
        except (TypeError, ValueError):
            cvss = None
        else:
            if 0.0 <= cvss <= 10.0:
                return cvss * 10.0
    return _SEVERITY_BASE[item.severity_label]


def _resolved_exposure(item: SecurityFindingInput, ctx: AssetContext) -> ExposureLevel:
    if item.exposure is not None:
        return item.exposure
    if ctx.internet_exposed:
        return ExposureLevel.INTERNET_FACING
    if ctx.environment in {Environment.PRODUCTION, Environment.STAGING}:
        return ExposureLevel.INTERNAL_REACHABLE
    return ExposureLevel.INTERNAL_REACHABLE


def _resolved_data_sensitivity(item: SecurityFindingInput, ctx: AssetContext) -> DataSensitivity:
    return item.data_sensitivity if item.data_sensitivity is not None else ctx.data_sensitivity


class SecurityRiskScorer:
    """Weighted, explainable security risk scorer."""

    score_type: ScoreType = ScoreType.SECURITY_RISK
    score_version: str = SECURITY_SCORE_VERSION

    def score(self, item: SecurityFindingInput, context: AssetContext) -> ScoreResult:
        exposure = _resolved_exposure(item, context)
        data_sensitivity = _resolved_data_sensitivity(item, context)

        factors: dict[str, float] = {
            "base_severity": _base_severity(item),
            "exploit_maturity": _EXPLOIT[item.exploit_maturity],
            "exposure": _EXPOSURE[exposure],
            "asset_criticality": clamp(context.criticality * 20.0),
            "blast_radius": _BLAST[item.blast_radius],
            "data_sensitivity": _DATA[data_sensitivity],
            "remediation_urgency": _REMEDIATION_URGENCY[item.remediation_type],
            "control_gap": _CONTROL_GAP[item.compensating_controls],
        }

        baseline = weighted_sum(factors, _WEIGHTS)

        # --- Priority adjustments -----------------------------------------
        adjustments: dict[str, float] = {}

        if (
            item.remediation_type in _SIMPLE_REMEDIATIONS
            and baseline >= 70.0
        ):
            adjustments["quick_fix_bonus"] = 8.0

        if (
            context.environment in {Environment.DEVELOPMENT, Environment.LAB}
            and context.criticality <= 2
        ):
            adjustments["defer_penalty"] = -10.0

        if (
            item.exploit_maturity is ExploitMaturity.KNOWN_EXPLOITED
            and exposure is ExposureLevel.INTERNET_FACING
        ):
            adjustments["escalation_bonus"] = 12.0

        final = clamp(baseline + sum(adjustments.values()))
        band = band_for_score(final)
        priority = priority_for_band(band)

        # Persist *all* details in the factors dict so the score is auditable.
        recorded = {**factors, "_baseline": round(baseline, 2), **adjustments}

        unknown_count = sum(
            [
                item.exploit_maturity is ExploitMaturity.UNKNOWN,
                item.exposure is None and not context.internet_exposed
                and context.environment is Environment.UNKNOWN,
                item.blast_radius is BlastRadius.UNKNOWN,
                data_sensitivity is DataSensitivity.UNKNOWN,
                item.compensating_controls is CompensatingControls.UNKNOWN,
                item.remediation_type is None,
            ]
        )
        confidence = derive_confidence(unknown_count)

        explanation = _build_explanation(item, context, exposure, data_sensitivity,
                                         factors, adjustments, baseline, final)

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
    item: SecurityFindingInput,
    ctx: AssetContext,
    exposure: ExposureLevel,
    data_sensitivity: DataSensitivity,
    factors: dict[str, float],
    adjustments: dict[str, float],
    baseline: float,
    final: float,
) -> str:
    top = sorted(factors.items(), key=lambda kv: kv[1], reverse=True)[:3]
    top_str = ", ".join(f"{k}={v:.0f}" for k, v in top)
    parts = [
        f"Baseline {baseline:.1f} on asset '{ctx.name}' ({ctx.asset_type.value},"
        f" {ctx.environment.value}, criticality={ctx.criticality}).",
        f"Severity={item.severity_label.value}; exposure={exposure.value};"
        f" data_sensitivity={data_sensitivity.value};"
        f" exploit={item.exploit_maturity.value}.",
        f"Top factors: {top_str}.",
    ]
    if adjustments:
        adj_str = ", ".join(f"{k}{v:+.0f}" for k, v in adjustments.items())
        parts.append(f"Adjustments: {adj_str}.")
    parts.append(f"Final {final:.1f} ({band_for_score(final).value}).")
    return " ".join(parts)
