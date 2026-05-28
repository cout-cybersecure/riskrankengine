"""Pydantic schemas for findings, evidence, and remediations."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from app.core.enums import (
    EstimatedEffort,
    EvidenceType,
    FindingStatus,
    FindingType,
    RemediationType,
    SeverityLabel,
)

if TYPE_CHECKING:
    from app.schemas.score import ScoreRead


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    finding_id: str | None
    metric_signal_id: str | None
    evidence_type: EvidenceType
    content: str
    source: str | None
    collected_at: datetime
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("extra_metadata", "metadata"),
    )


class RemediationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    finding_id: str | None
    metric_signal_id: str | None
    title: str
    description: str | None
    remediation_type: RemediationType
    estimated_effort: EstimatedEffort
    risk_reduction: float
    priority: int
    validation_method: str | None
    automation_hint: str | None
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("extra_metadata", "metadata"),
    )


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_run_id: str
    asset_id: str
    finding_type: FindingType
    title: str
    description: str | None
    category: str | None
    severity_label: SeverityLabel
    raw_severity: str | None
    cve_id: str | None
    cwe_id: str | None
    control_refs: list[str]
    source_tool: str
    source_rule_id: str | None
    first_seen: datetime
    last_seen: datetime
    status: FindingStatus
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("extra_metadata", "metadata"),
    )


class FindingDetail(FindingRead):
    evidence: list[EvidenceRead] = Field(default_factory=list)
    scores: list[ScoreRead] = Field(default_factory=list)
    remediations: list[RemediationRead] = Field(default_factory=list)


# Resolve forward refs.
from app.schemas.score import ScoreRead  # noqa: E402

FindingDetail.model_rebuild()


class FindingListFilters(BaseModel):
    """Filter parameters for GET /findings (used to validate query params)."""

    finding_type: FindingType | None = None
    severity_label: SeverityLabel | None = None
    asset_id: str | None = None
    status: FindingStatus | None = None
    score_band: str | None = None  # validated via enum at the route level
    source_tool: str | None = None
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)
