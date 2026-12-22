from typer.testing import CliRunner

from mqttaudit import __version__
from mqttaudit.cli import app

runner = CliRunner()


def test_help_shows_description_and_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Security audit and hardening" in result.output
    assert "scan" in result.output
    assert "checks" in result.output


def test_version_prints_package_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == f"mqttaudit {__version__}"


def test_checks_lists_the_planned_catalogue() -> None:
    result = runner.invoke(app, ["checks"])
    assert result.exit_code == 0
    for check_id in ("MQTT-001", "MQTT-004", "MQTT-008"):
        assert check_id in result.output
    assert "planned for v0.1" in result.output


def test_scan_says_the_engine_is_not_implemented_yet() -> None:
    result = runner.invoke(app, ["scan", "--host", "127.0.0.1"])
    assert result.exit_code == 2
    assert "not implemented yet" in result.output


def test_scan_rejects_an_invalid_fail_on_threshold() -> None:
    result = runner.invoke(app, ["scan", "--host", "127.0.0.1", "--fail-on", "banana"])
    assert result.exit_code == 2
    assert "banana" in result.output
