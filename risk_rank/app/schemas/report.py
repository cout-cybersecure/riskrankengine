"""Pydantic schemas for reports."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.score import TopItem


class SeverityCounts(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class RecommendedAction(BaseModel):
    title: str
    rationale: str
    target_kind: str  # "finding" or "metric_signal"
    target_id: str
    suggested_remediation_type: str | None = None
    suggested_effort: str | None = None


class ExecutiveSummary(BaseModel):
    scan_run_id: str
    total_assets: int
    total_findings: int
    total_metric_signals: int
    severity_counts: SeverityCounts
    score_band_counts: dict[str, int] = Field(default_factory=dict)
    top_security_risks: list[TopItem] = Field(default_factory=list)
    top_performance_priorities: list[TopItem] = Field(default_factory=list)
    top_unified_priorities: list[TopItem] = Field(default_factory=list)
    recommended_first_actions: list[RecommendedAction] = Field(default_factory=list)


class RiskCluster(BaseModel):
    label: str
    rationale: str
    finding_ids: list[str]
    representative_score: float
    score_band: str


class PerformanceCluster(BaseModel):
    label: str
    rationale: str
    metric_signal_ids: list[str]
    representative_score: float
    score_band: str


class ArchitectureConcern(BaseModel):
    label: str
    rationale: str
    affected_assets: list[str]
    suggested_direction: str


class RemediationPhase(BaseModel):
    phase: int
    title: str
    description: str
    items: list[dict[str, Any]] = Field(default_factory=list)


class ValidationPlanItem(BaseModel):
    target_kind: str
    target_id: str
    method: str
    success_criteria: str


class CurrentStateSummary(BaseModel):
    asset_breakdown: dict[str, int]
    environment_breakdown: dict[str, int]
    internet_exposed_assets: int
    total_findings: int
    total_metric_signals: int


class BlueprintSeed(BaseModel):
    scan_run_id: str
    current_state_summary: CurrentStateSummary
    risk_clusters: list[RiskCluster] = Field(default_factory=list)
    performance_clusters: list[PerformanceCluster] = Field(default_factory=list)
    architecture_concerns: list[ArchitectureConcern] = Field(default_factory=list)
    recommended_remediation_phases: list[RemediationPhase] = Field(default_factory=list)
    validation_plan: list[ValidationPlanItem] = Field(default_factory=list)
