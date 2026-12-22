"""Domain models shared by the scan engine, checks and report renderers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path


class Severity(StrEnum):
    """Severity of a finding, from informational to critical."""

    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    @property
    def rank(self) -> int:
        """Numeric rank for comparisons; higher means more severe."""
        return _SEVERITY_RANK[self]

    @classmethod
    def parse(cls, value: str) -> Severity:
        """Parse a case-insensitive severity name."""
        normalized = value.strip().lower()
        try:
            return cls(normalized)
        except ValueError:
            valid = ", ".join(member.value for member in cls)
            raise ValueError(f"unknown severity {value!r}; expected one of: {valid}") from None


_SEVERITY_RANK: dict[Severity, int] = {
    Severity.INFO: 0,
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4,
}


class RiskLevel(StrEnum):
    """Overall risk level for a scan."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CheckMode(StrEnum):
    """How a check interacts with the target broker."""

    PASSIVE = "passive"
    ACTIVE = "active"
    CONFIG = "config"


class CheckStatus(StrEnum):
    """Outcome of running a single check."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class CheckMeta:
    """Static description of a check, used by the catalogue and reports."""

    id: str
    title: str
    severity: Severity
    mode: CheckMode
    description: str = ""


@dataclass(slots=True)
class Finding:
    """A single issue reported by a check."""

    check_id: str
    severity: Severity
    title: str
    impact: str
    evidence: list[str] = field(default_factory=list)
    remediation: str | None = None
    references: list[str] = field(default_factory=list)


@dataclass(slots=True)
class CheckResult:
    """The outcome of running one check against a target."""

    check: CheckMeta
    status: CheckStatus
    summary: str = ""
    findings: list[Finding] = field(default_factory=list)
    skip_reason: str | None = None
    error: str | None = None

    def __post_init__(self) -> None:
        if self.status is CheckStatus.FAILED and not self.findings:
            raise ValueError("a FAILED check must include at least one finding")
        if self.status is CheckStatus.SKIPPED and not self.skip_reason:
            raise ValueError("a SKIPPED check must include a skip_reason")
        if self.status is CheckStatus.ERROR and not self.error:
            raise ValueError("an ERROR check must include an error message")


@dataclass(slots=True)
class ScanTarget:
    """Connection details and options for a broker audit."""

    host: str
    port: int = 1883
    username: str | None = None
    password: str | None = field(default=None, repr=False)
    tls: bool = False
    tls_ca: Path | None = None
    tls_insecure: bool = False
    config_path: Path | None = None
    timeout: float = 5.0
    active: bool = False

    def __post_init__(self) -> None:
        if not self.host.strip():
            raise ValueError("host must not be empty")
        if not 1 <= self.port <= 65535:
            raise ValueError("port must be between 1 and 65535")
        if self.timeout <= 0:
            raise ValueError("timeout must be positive")


@dataclass(slots=True)
class ScanResult:
    """Aggregated result of an audit, consumed by every report renderer."""

    target: ScanTarget
    results: list[CheckResult] = field(default_factory=list)
    score: int | None = None
    risk_level: RiskLevel = RiskLevel.NONE
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    duration_seconds: float | None = None

    @property
    def findings(self) -> list[Finding]:
        """All findings from every check, in the order the checks ran."""
        return [finding for result in self.results for finding in result.findings]

    def has_findings_at_or_above(self, threshold: Severity) -> bool:
        """Whether any finding is at least as severe as ``threshold``."""
        return any(finding.severity.rank >= threshold.rank for finding in self.findings)
