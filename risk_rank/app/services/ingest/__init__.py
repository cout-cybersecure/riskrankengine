"""Ingest pipeline: adapter selection, normalization, and persistence."""

from app.services.ingest.base import (
    NormalizedAsset,
    NormalizedEvidence,
    NormalizedFinding,
    NormalizedMetricSignal,
    NormalizedScan,
    IngestAdapter,
    get_adapter,
    register_adapter,
    registered_tools,
)
from app.services.ingest.normalizer import IngestService

# Importing the adapter modules triggers their @register_adapter side effects.
from app.services.ingest.adapters import (  # noqa: F401
    generic_json_adapter,
    nmap_adapter,
    opentelemetry_adapter,
    prowler_adapter,
    trivy_adapter,
)

__all__ = [
    "NormalizedAsset",
    "NormalizedEvidence",
    "NormalizedFinding",
    "NormalizedMetricSignal",
    "NormalizedScan",
    "IngestAdapter",
    "IngestService",
    "get_adapter",
    "register_adapter",
    "registered_tools",
]
