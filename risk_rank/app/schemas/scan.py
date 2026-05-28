"""Pydantic schemas for scan runs, metric signals, and import I/O."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from app.core.enums import MetricCategory, ScanStatus, ScanType, TrendDirection


class ScanRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_tool: str
    scan_type: ScanType
    started_at: datetime | None
    completed_at: datetime | None
    imported_at: datetime
    raw_summary: dict[str, Any] | None
    status: ScanStatus


class MetricSignalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    asset_id: str
    scan_run_id: str
    metric_name: str
    metric_category: MetricCategory
    value: float
    unit: str | None
    threshold: float | None
    window: str | None
    percentile: float | None
    trend: TrendDirection
    # The ORM attribute is named ``extra_metadata`` (column "metadata"). The
    # alias lets Pydantic read it from the ORM while exposing the spec name.
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("extra_metadata", "metadata"),
    )


class ImportRequest(BaseModel):
    """POST /scans/import body."""

    source_tool: str = Field(min_length=1, max_length=128)
    scan_type: ScanType = ScanType.MIXED
    payload: dict[str, Any]


class ImportCounts(BaseModel):
    assets: int = 0
    findings: int = 0
    metric_signals: int = 0
    evidence: int = 0


class ImportResponse(BaseModel):
    scan_run_id: str
    status: ScanStatus
    counts: ImportCounts
