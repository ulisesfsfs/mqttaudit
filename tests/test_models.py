import pytest

from mqttaudit.checks import PLANNED_CHECKS
from mqttaudit.models import (
    CheckMeta,
    CheckMode,
    CheckResult,
    CheckStatus,
    Finding,
    RiskLevel,
    ScanResult,
    ScanTarget,
    Severity,
)

PASSIVE_META = CheckMeta(
    id="MQTT-001",
    title="Anonymous access allowed",
    severity=Severity.CRITICAL,
    mode=CheckMode.PASSIVE,
)


def make_finding(severity: Severity = Severity.HIGH) -> Finding:
    return Finding(
        check_id="MQTT-002",
        severity=severity,
        title="Wildcard subscription allowed",
        impact="Any client can read every topic.",
    )


class TestSeverity:
    def test_rank_orders_severities(self) -> None:
        ordered = [
            Severity.INFO,
            Severity.LOW,
            Severity.MEDIUM,
            Severity.HIGH,
            Severity.CRITICAL,
        ]
        ranks = [severity.rank for severity in ordered]
        assert ranks == sorted(ranks)
        assert len(set(ranks)) == len(ranks)

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("high", Severity.HIGH),
            ("  CRITICAL ", Severity.CRITICAL),
            ("Low", Severity.LOW),
        ],
    )
    def test_parse_accepts_case_and_whitespace(self, raw: str, expected: Severity) -> None:
        assert Severity.parse(raw) is expected

    def test_parse_rejects_unknown_value(self) -> None:
        with pytest.raises(ValueError, match="expected one of"):
            Severity.parse("banana")


class TestCheckResultValidation:
    def test_passed_requires_only_metadata(self) -> None:
        result = CheckResult(check=PASSIVE_META, status=CheckStatus.PASSED)
        assert result.summary == ""
        assert result.findings == []

    def test_failed_requires_a_finding(self) -> None:
        with pytest.raises(ValueError, match="FAILED check must include at least one finding"):
            CheckResult(check=PASSIVE_META, status=CheckStatus.FAILED)

    def test_failed_with_a_finding_is_valid(self) -> None:
        result = CheckResult(
            check=PASSIVE_META,
            status=CheckStatus.FAILED,
            findings=[make_finding(Severity.CRITICAL)],
        )
        assert len(result.findings) == 1

    def test_skipped_requires_a_reason(self) -> None:
        with pytest.raises(ValueError, match="SKIPPED check must include a skip_reason"):
            CheckResult(check=PASSIVE_META, status=CheckStatus.SKIPPED)

    def test_skipped_with_a_reason_is_valid(self) -> None:
        result = CheckResult(
            check=PASSIVE_META,
            status=CheckStatus.SKIPPED,
            skip_reason="no --config file provided",
        )
        assert result.skip_reason == "no --config file provided"

    def test_error_requires_a_message(self) -> None:
        with pytest.raises(ValueError, match="ERROR check must include an error message"):
            CheckResult(check=PASSIVE_META, status=CheckStatus.ERROR)


class TestScanTarget:
    def test_defaults(self) -> None:
        target = ScanTarget(host="127.0.0.1")
        assert target.port == 1883
        assert target.timeout == 5.0
        assert target.active is False
        assert target.tls is False

    @pytest.mark.parametrize("host", ["", "   "])
    def test_rejects_empty_host(self, host: str) -> None:
        with pytest.raises(ValueError, match="host must not be empty"):
            ScanTarget(host=host)

    @pytest.mark.parametrize("port", [0, -1, 65536])
    def test_rejects_invalid_port(self, port: int) -> None:
        with pytest.raises(ValueError, match="port must be between 1 and 65535"):
            ScanTarget(host="127.0.0.1", port=port)

    @pytest.mark.parametrize("timeout", [0.0, -2.0])
    def test_rejects_non_positive_timeout(self, timeout: float) -> None:
        with pytest.raises(ValueError, match="timeout must be positive"):
            ScanTarget(host="127.0.0.1", timeout=timeout)

    def test_password_is_hidden_from_repr(self) -> None:
        target = ScanTarget(host="127.0.0.1", username="audit", password="super-secret")
        assert "super-secret" not in repr(target)
        assert "audit" in repr(target)


class TestScanResult:
    def test_new_result_has_no_findings_and_no_risk(self) -> None:
        result = ScanResult(target=ScanTarget(host="127.0.0.1"))
        assert result.findings == []
        assert result.risk_level is RiskLevel.NONE
        assert result.score is None
        assert result.duration_seconds is None

    def test_findings_are_flattened_in_check_order(self) -> None:
        first = CheckResult(
            check=PASSIVE_META,
            status=CheckStatus.FAILED,
            findings=[make_finding(Severity.CRITICAL)],
        )
        second = CheckResult(
            check=PASSIVE_META,
            status=CheckStatus.FAILED,
            findings=[make_finding(Severity.LOW), make_finding(Severity.MEDIUM)],
        )
        result = ScanResult(target=ScanTarget(host="127.0.0.1"), results=[first, second])
        assert [finding.severity for finding in result.findings] == [
            Severity.CRITICAL,
            Severity.LOW,
            Severity.MEDIUM,
        ]

    def test_has_findings_at_or_above(self) -> None:
        result = ScanResult(target=ScanTarget(host="127.0.0.1"))
        assert result.has_findings_at_or_above(Severity.MEDIUM) is False

        result.results.append(
            CheckResult(
                check=PASSIVE_META,
                status=CheckStatus.FAILED,
                findings=[make_finding(Severity.MEDIUM)],
            )
        )
        assert result.has_findings_at_or_above(Severity.MEDIUM) is True
        assert result.has_findings_at_or_above(Severity.HIGH) is False
        assert result.has_findings_at_or_above(Severity.LOW) is True

    def test_finding_lists_are_not_shared(self) -> None:
        first = make_finding()
        second = make_finding()
        first.evidence.append("topic: home/#")
        assert second.evidence == []

    def test_catalogue_ids_are_unique(self) -> None:
        ids = [check.id for check in PLANNED_CHECKS]
        assert len(ids) == len(set(ids))
