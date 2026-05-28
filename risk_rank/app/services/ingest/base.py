"""Ingest pipeline primitives.

Each scanner has its own adapter that turns raw input into the same
:class:`NormalizedScan` DTO. The DTOs are deliberately decoupled from the ORM
so external scanner formats can change without rippling through the database
or scoring layer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import (
    AssetType,
    Environment,
    EvidenceType,
    FindingStatus,
    FindingType,
    MetricCategory,
    SeverityLabel,
    TrendDirection,
)


class NormalizedEvidence(BaseModel):
    model_config = ConfigDict(extra="ignore")

    evidence_type: EvidenceType = EvidenceType.SCANNER_OUTPUT
    content: str
    source: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class NormalizedAsset(BaseModel):
    model_config = ConfigDict(extra="ignore")

    # ``ref`` is the in-payload key used by findings/metrics to point back to
    # this asset. The persistence layer rewrites it to the DB id.
    ref: str
    name: str
    asset_type: AssetType = AssetType.UNKNOWN
    environment: Environment = Environment.UNKNOWN
    criticality: int = Field(default=3, ge=1, le=5)
    internet_exposed: bool = False
    business_function: str | None = None
    owner: str | None = None
    tags: list[str] = Field(default_factory=list)


class NormalizedFinding(BaseModel):
    model_config = ConfigDict(extra="ignore")

    asset_ref: str
    finding_type: FindingType
    title: str
    description: str | None = None
    category: str | None = None
    severity_label: SeverityLabel = SeverityLabel.MEDIUM
    raw_severity: str | None = None
    cve_id: str | None = None
    cwe_id: str | None = None
    control_refs: list[str] = Field(default_factory=list)
    source_rule_id: str | None = None
    status: FindingStatus = FindingStatus.OPEN
    metadata: dict[str, Any] = Field(default_factory=dict)
    evidence: list[NormalizedEvidence] = Field(default_factory=list)


class NormalizedMetricSignal(BaseModel):
    model_config = ConfigDict(extra="ignore")

    asset_ref: str
    metric_name: str
    metric_category: MetricCategory
    value: float
    unit: str | None = None
    threshold: float | None = None
    window: str | None = None
    percentile: float | None = None
    trend: TrendDirection = TrendDirection.UNKNOWN
    metadata: dict[str, Any] = Field(default_factory=dict)
    evidence: list[NormalizedEvidence] = Field(default_factory=list)


class NormalizedScan(BaseModel):
    """The full output of an adapter — what the persistence layer consumes."""

    model_config = ConfigDict(extra="ignore")

    assets: list[NormalizedAsset] = Field(default_factory=list)
    findings: list[NormalizedFinding] = Field(default_factory=list)
    metric_signals: list[NormalizedMetricSignal] = Field(default_factory=list)
    raw_summary: dict[str, Any] | None = None


class IngestAdapter(ABC):
    """Abstract base for all ingest adapters.

    Adapters must be:

    * **Pure** — same input → same output, no I/O, no clocks.
    * **Decoupled** — they return DTOs (above), never ORM objects.
    * **Tolerant** — accept the subset of the scanner's format they need and
      ignore unknown fields; raise a ``ValueError`` (turned into an
      ``IngestError`` by the service) only for unrecoverable input.
    """

    #: The value matched against ``ImportRequest.source_tool``.
    source_tool: str = ""

    @abstractmethod
    def parse(self, payload: dict[str, Any]) -> NormalizedScan: ...


# --- Registry -----------------------------------------------------------------

_REGISTRY: dict[str, type[IngestAdapter]] = {}


def register_adapter(adapter_cls: type[IngestAdapter]) -> type[IngestAdapter]:
    """Register an adapter class by its ``source_tool`` string."""
    if not adapter_cls.source_tool:
        raise ValueError(f"Adapter {adapter_cls.__name__} has empty source_tool")
    _REGISTRY[adapter_cls.source_tool] = adapter_cls
    return adapter_cls


def get_adapter(source_tool: str) -> IngestAdapter:
    cls = _REGISTRY.get(source_tool)
    if cls is None:
        raise KeyError(source_tool)
    return cls()


def registered_tools() -> list[str]:
    return sorted(_REGISTRY.keys())
