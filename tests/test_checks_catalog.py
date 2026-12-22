import re

from mqttaudit.checks import PLANNED_CHECKS
from mqttaudit.models import CheckMeta, CheckMode, Severity

EXPECTED_IDS = [f"MQTT-{number:03d}" for number in range(1, 9)]


def test_catalogue_has_the_eight_planned_checks_in_order() -> None:
    assert [check.id for check in PLANNED_CHECKS] == EXPECTED_IDS


def test_ids_follow_the_mqtt_nnn_format() -> None:
    for check in PLANNED_CHECKS:
        assert re.fullmatch(r"MQTT-\d{3}", check.id)


def test_every_entry_is_a_well_formed_check() -> None:
    for check in PLANNED_CHECKS:
        assert isinstance(check, CheckMeta)
        assert check.title.strip()
        assert check.description.strip()
        assert isinstance(check.severity, Severity)
        assert isinstance(check.mode, CheckMode)


def test_expected_severities_and_modes() -> None:
    by_id = {check.id: check for check in PLANNED_CHECKS}
    assert by_id["MQTT-001"].severity is Severity.CRITICAL
    assert by_id["MQTT-001"].mode is CheckMode.PASSIVE
    assert by_id["MQTT-006"].mode is CheckMode.ACTIVE
    assert by_id["MQTT-007"].mode is CheckMode.CONFIG
