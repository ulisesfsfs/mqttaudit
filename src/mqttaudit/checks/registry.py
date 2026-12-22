"""Planned checks for v0.1.

These entries document the intended check catalogue. They are not implemented
yet; each check gets its own module and tests as it is built.
"""

from ..models import CheckMeta, CheckMode, Severity

PLANNED_CHECKS: tuple[CheckMeta, ...] = (
    CheckMeta(
        id="MQTT-001",
        title="Anonymous access allowed",
        severity=Severity.CRITICAL,
        mode=CheckMode.PASSIVE,
        description="Broker accepts connections without credentials.",
    ),
    CheckMeta(
        id="MQTT-002",
        title="Wildcard subscription allowed",
        severity=Severity.HIGH,
        mode=CheckMode.PASSIVE,
        description=(
            "Auditing client can subscribe to wildcard filters and read topics it should not."
        ),
    ),
    CheckMeta(
        id="MQTT-003",
        title="Unencrypted MQTT listener",
        severity=Severity.MEDIUM,
        mode=CheckMode.PASSIVE,
        description="Reachable MQTT listener without TLS.",
    ),
    CheckMeta(
        id="MQTT-004",
        title="Retained sensor data exposed",
        severity=Severity.MEDIUM,
        mode=CheckMode.PASSIVE,
        description="Retained messages expose device state to new subscribers.",
    ),
    CheckMeta(
        id="MQTT-005",
        title="$SYS metrics exposed to unauthenticated clients",
        severity=Severity.LOW,
        mode=CheckMode.PASSIVE,
        description="Broker metrics are readable without authentication.",
    ),
    CheckMeta(
        id="MQTT-006",
        title="Actuator topics reachable",
        severity=Severity.HIGH,
        mode=CheckMode.ACTIVE,
        description=(
            "Control topics are visible to the auditing identity; write access is probed "
            "only in opt-in active mode."
        ),
    ),
    CheckMeta(
        id="MQTT-007",
        title="Insecure Mosquitto configuration",
        severity=Severity.HIGH,
        mode=CheckMode.CONFIG,
        description=(
            "Mosquitto config allows anonymous access, lacks password/ACL settings, "
            "or defines overly broad ACL patterns."
        ),
    ),
    CheckMeta(
        id="MQTT-008",
        title="TLS certificate or protocol weaknesses",
        severity=Severity.MEDIUM,
        mode=CheckMode.PASSIVE,
        description="TLS certificate expired, untrusted or weak protocol/cipher.",
    ),
)
