"""Canonical enumerations for the normalized internal model.

These are shared by the ORM models, the Pydantic schemas, and the scoring
services. Keeping them in one place means external scanner formats can change
without the core vocabulary drifting. All values are lowercase strings so they
round-trip cleanly through JSON, the database, and API responses.
"""

from __future__ import annotations

from enum import StrEnum


class AssetType(StrEnum):
    SERVER = "server"
    WORKSTATION = "workstation"
    CONTAINER = "container"
    KUBERNETES_WORKLOAD = "kubernetes_workload"
    CLOUD_RESOURCE = "cloud_resource"
    DATABASE = "database"
    APPLICATION = "application"
    API = "api"
    NETWORK_DEVICE = "network_device"
    IDENTITY_SYSTEM = "identity_system"
    STORAGE = "storage"
    GPU_HOST = "gpu_host"
    UNKNOWN = "unknown"


class Environment(StrEnum):
    PRODUCTION = "production"
    STAGING = "staging"
    DEVELOPMENT = "development"
    LAB = "lab"
    UNKNOWN = "unknown"


class ScanType(StrEnum):
    VULNERABILITY = "vulnerability"
    CONFIGURATION = "configuration"
    CLOUD_POSTURE = "cloud_posture"
    CODE_SECURITY = "code_security"
    CONTAINER_SECURITY = "container_security"
    PERFORMANCE = "performance"
    OBSERVABILITY = "observability"
    DATABASE = "database"
    HARDWARE = "hardware"
    MIXED = "mixed"


class ScanStatus(StrEnum):
    PENDING = "pending"
    IMPORTING = "importing"
    COMPLETED = "completed"
    SCORED = "scored"
    FAILED = "failed"


class FindingType(StrEnum):
    VULNERABILITY = "vulnerability"
    MISCONFIGURATION = "misconfiguration"
    EXPOSURE = "exposure"
    IDENTITY_RISK = "identity_risk"
    DEPENDENCY_RISK = "dependency_risk"
    CONTAINER_RISK = "container_risk"
    KUBERNETES_RISK = "kubernetes_risk"
    CLOUD_RISK = "cloud_risk"
    PERFORMANCE_BOTTLENECK = "performance_bottleneck"
    COST_WASTE = "cost_waste"
    RELIABILITY_RISK = "reliability_risk"
    HARDWARE_CONSTRAINT = "hardware_constraint"
    CAPACITY_RISK = "capacity_risk"


class FindingStatus(StrEnum):
    OPEN = "open"
    TRIAGED = "triaged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    ACCEPTED_RISK = "accepted_risk"
    FALSE_POSITIVE = "false_positive"


class SeverityLabel(StrEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class MetricCategory(StrEnum):
    LATENCY = "latency"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    CPU = "cpu"
    MEMORY = "memory"
    DISK_IO = "disk_io"
    NETWORK = "network"
    DATABASE = "database"
    GPU = "gpu"
    STORAGE_HEALTH = "storage_health"
    COST = "cost"
    CAPACITY = "capacity"
    AVAILABILITY = "availability"


class TrendDirection(StrEnum):
    IMPROVING = "improving"
    STABLE = "stable"
    WORSENING = "worsening"
    UNKNOWN = "unknown"


class EvidenceType(StrEnum):
    SCANNER_OUTPUT = "scanner_output"
    COMMAND_OUTPUT = "command_output"
    METRIC_SNAPSHOT = "metric_snapshot"
    LOG_EXCERPT = "log_excerpt"
    TRACE_SAMPLE = "trace_sample"
    CONFIGURATION = "configuration"
    BENCHMARK_RESULT = "benchmark_result"
    SCREENSHOT_REFERENCE = "screenshot_reference"
    MANUAL_NOTE = "manual_note"


class ScoreType(StrEnum):
    SECURITY_RISK = "security_risk"
    PERFORMANCE_IMPORTANCE = "performance_importance"
    UNIFIED_PRIORITY = "unified_priority"


class ScoreBand(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RemediationType(StrEnum):
    PATCH = "patch"
    CONFIGURATION_CHANGE = "configuration_change"
    ACCESS_CONTROL_CHANGE = "access_control_change"
    NETWORK_CHANGE = "network_change"
    ARCHITECTURE_CHANGE = "architecture_change"
    SCALING_CHANGE = "scaling_change"
    CODE_CHANGE = "code_change"
    DEPENDENCY_UPDATE = "dependency_update"
    MONITORING_CHANGE = "monitoring_change"
    HARDWARE_UPGRADE = "hardware_upgrade"
    MIGRATION = "migration"
    INVESTIGATION = "investigation"


# --- Scoring-input vocabularies -------------------------------------------------
# These describe qualitative context used by the scorers. They live in finding /
# metric / asset metadata and default to UNKNOWN when a scanner does not provide
# them, which keeps scoring deterministic regardless of source completeness.


class ExploitMaturity(StrEnum):
    KNOWN_EXPLOITED = "known_exploited"
    PUBLIC_EXPLOIT = "public_exploit"
    PROOF_OF_CONCEPT = "proof_of_concept"
    THEORETICAL = "theoretical"
    UNKNOWN = "unknown"


class ExposureLevel(StrEnum):
    INTERNET_FACING = "internet_facing"
    INTERNAL_REACHABLE = "internal_reachable"
    ISOLATED = "isolated"
    UNKNOWN = "unknown"


class BlastRadius(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class DataSensitivity(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    REGULATED = "regulated"
    UNKNOWN = "unknown"


class CompensatingControls(StrEnum):
    STRONG = "strong"
    PARTIAL = "partial"
    WEAK = "weak"
    UNKNOWN = "unknown"


class UserImpact(StrEnum):
    USER_FACING = "user_facing"
    INTERNAL_BATCH = "internal_batch"
    BACKGROUND_TASK = "background_task"
    UNKNOWN = "unknown"


class Recurrence(StrEnum):
    ONE_TIME = "one_time"
    INTERMITTENT = "intermittent"
    FREQUENT = "frequent"
    CONSTANT = "constant"
    UNKNOWN = "unknown"


class CapacityHeadroom(StrEnum):
    HEALTHY = "healthy"
    CONSTRAINED = "constrained"
    EXHAUSTED = "exhausted"
    UNKNOWN = "unknown"


class EstimatedEffort(StrEnum):
    TRIVIAL = "trivial"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
