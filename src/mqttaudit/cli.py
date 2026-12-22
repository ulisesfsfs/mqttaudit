"""Command-line interface for mqttaudit."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .checks import PLANNED_CHECKS
from .models import Severity

app = typer.Typer(
    name="mqttaudit",
    help="Security audit and hardening for Mosquitto and MQTT brokers.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()
err_console = Console(stderr=True)


class OutputFormat(StrEnum):
    """Supported output formats."""

    CONSOLE = "console"
    JSON = "json"
    SARIF = "sarif"


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"mqttaudit {__version__}")
        raise typer.Exit()


@app.callback()
def _callback(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = False,
) -> None:
    """Security audit and hardening for Mosquitto and MQTT brokers."""


@app.command("checks")
def list_checks() -> None:
    """List the security checks in the catalogue."""
    table = Table(title="mqttaudit checks — planned for v0.1")
    table.add_column("ID", style="bold cyan", no_wrap=True)
    table.add_column("Severity", no_wrap=True)
    table.add_column("Mode", no_wrap=True)
    table.add_column("Title")

    for check in PLANNED_CHECKS:
        table.add_row(check.id, check.severity.value.upper(), check.mode.value, check.title)

    console.print(table)
    console.print("[dim]None implemented yet — the v0.1 scan engine is next.[/dim]")


@app.command("scan")
def scan(
    host: Annotated[
        str | None,
        typer.Option("--host", "-H", help="Broker hostname or IP address."),
    ] = None,
    port: Annotated[
        int,
        typer.Option("--port", "-p", help="Broker port."),
    ] = 1883,
    username: Annotated[
        str | None,
        typer.Option("--username", "-u", help="Username for authenticated checks."),
    ] = None,
    password_env: Annotated[
        str | None,
        typer.Option(
            "--password-env",
            metavar="VAR",
            help="Read the password from this environment variable.",
        ),
    ] = None,
    config: Annotated[
        Path | None,
        typer.Option("--config", "-c", help="Path to a mosquitto.conf file to audit."),
    ] = None,
    tls: Annotated[
        bool,
        typer.Option("--tls", help="Connect to the broker using TLS."),
    ] = False,
    wizard: Annotated[
        bool,
        typer.Option("--wizard", help="Ask for connection details interactively."),
    ] = False,
    active: Annotated[
        bool,
        typer.Option("--active", help="Enable opt-in active checks."),
    ] = False,
    fail_on: Annotated[
        str,
        typer.Option("--fail-on", help="Minimum severity that causes exit code 1."),
    ] = "high",
    output_format: Annotated[
        OutputFormat,
        typer.Option("--format", help="Output format."),
    ] = OutputFormat.CONSOLE,
    report: Annotated[
        Path | None,
        typer.Option("--report", help="Write a self-contained HTML report to this path."),
    ] = None,
) -> None:
    """Audit an MQTT broker (scan engine ships in v0.1)."""
    try:
        Severity.parse(fail_on)
    except ValueError as exc:
        err_console.print(f"[red]Invalid value for --fail-on:[/red] {exc}")
        raise typer.Exit(code=2) from None

    # The options above define the planned v0.1 interface. The engine that uses
    # them is the next milestone; for now the command exits cleanly and says so.
    _ = (host, port, username, password_env, config, tls, wizard, active, output_format, report)

    err_console.print("[yellow]The scan engine is not implemented yet.[/yellow]")
    err_console.print("This is the project scaffold: CLI, data models and check catalogue.")
    err_console.print("Next step: the simulated smart-home lab and MQTT-001.")
    raise typer.Exit(code=2)


def main() -> None:
    """Console script entry point."""
    app()


if __name__ == "__main__":
    main()
