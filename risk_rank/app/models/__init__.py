"""ORM models.

Importing this package registers every model with ``Base.metadata`` so that
``create_all`` and Alembic autogeneration see the full schema.
"""

from app.models.asset import Asset
from app.models.evidence import Evidence
from app.models.finding import Finding
from app.models.metric_signal import MetricSignal
from app.models.remediation import Remediation
from app.models.scan import ScanRun
from app.models.score import Score

__all__ = [
    "Asset",
    "Evidence",
    "Finding",
    "MetricSignal",
    "Remediation",
    "ScanRun",
    "Score",
]
