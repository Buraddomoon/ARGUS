"""The version and readiness commands for the ARGUS CLI."""

import json
from dataclasses import dataclass
from enum import IntEnum, StrEnum
from http import HTTPStatus
from importlib.metadata import version as package_version
from os import environ
from typing import Annotated, Never, cast

import httpx
import typer
from rich.console import Console
from rich.table import Table

from argus_cli.config import (
    INVALID_SERVER_URL,
    ConfigError,
    UnknownProfile,
    readiness_url,
)

app = typer.Typer(help="ARGUS command-line interface.", add_completion=False)


class ExitCode(IntEnum):
    SUCCESS = 0
    GATE_FAILED = 1
    USAGE = 2
    SCANNER_FAILED = 3
    AUTHORIZATION = 4
    SERVER_UNAVAILABLE = 5
    INVALID_INPUT = 6
    PENDING = 7
    PARTIAL = 8
    INTERNAL_ERROR = 70


class Output(StrEnum):
    TABLE = "table"
    JSON = "json"


OutputOption = Annotated[Output | None, typer.Option(help="Result format.")]
ProfileOption = Annotated[str | None, typer.Option(help="Server profile.")]
NoColorOption = Annotated[bool, typer.Option("--no-color", help="Disable color.")]


@dataclass(frozen=True)
class Options:
    profile: str | None
    output: Output | None
    no_color: bool


@app.callback()
def main(
    ctx: typer.Context,
    profile: ProfileOption = None,
    output: OutputOption = None,
    no_color: NoColorOption = False,
) -> None:
    ctx.obj = Options(profile, output, no_color)


def render(
    data: dict[str, object],
    table: Table,
    output: Output | None,
    no_color: bool,
) -> None:
    stdout = typer.get_text_stream("stdout")
    if output == Output.JSON or (output is None and not stdout.isatty()):
        typer.echo(
            json.dumps(
                {
                    "schema": "argus.cli/v1",
                    "data": data,
                    "pagination": None,
                    "warnings": [],
                },
                allow_nan=False,
            )
        )
        return
    console = Console(
        file=stdout,
        markup=False,
        highlight=False,
        color_system=None if no_color or environ.get("NO_COLOR") else "auto",
    )
    console.print(table)


def fail(message: str, code: ExitCode) -> Never:
    typer.echo(message, err=True)
    raise typer.Exit(code)


def terminal_text(value: str) -> str:
    return "".join(character for character in value if character.isprintable())


def response_body(response: httpx.Response) -> dict[str, object] | None:
    try:
        data: object = response.json()
    except ValueError, RecursionError:
        return None
    return data if isinstance(data, dict) else None


def report_problem(response: httpx.Response, data: dict[str, object] | None) -> None:
    media_type = response.headers.get("content-type", "").partition(";")[0].strip()
    if media_type.lower() != "application/problem+json" or data is None:
        return
    for field in ("title", "detail", "request_id"):
        value = data.get(field)
        if isinstance(value, str):
            typer.echo(f"{field}={terminal_text(value)}", err=True)


@app.command()
def version(
    ctx: typer.Context,
    output: OutputOption = None,
    no_color: NoColorOption = False,
) -> None:
    """Show the installed ARGUS CLI version."""
    options = cast(Options, ctx.obj)
    installed = package_version("argus-cli")
    table = Table("Name", "Version", header_style="bold cyan")
    table.add_row("argus", installed)
    render(
        {"version": installed},
        table,
        output or options.output,
        no_color or options.no_color,
    )


@app.command()
def status(
    ctx: typer.Context,
    profile: ProfileOption = None,
    output: OutputOption = None,
    no_color: NoColorOption = False,
) -> None:
    """Show readiness and component health from the ARGUS server."""
    options = cast(Options, ctx.obj)
    try:
        url = readiness_url(profile if profile is not None else options.profile)
    except UnknownProfile as error:
        fail(str(error), ExitCode.USAGE)
    except ConfigError as error:
        fail(str(error), ExitCode.INVALID_INPUT)

    try:
        response = httpx.get(
            url,
            headers={"Accept": "application/json, application/problem+json"},
            timeout=5,
        )
    except UnicodeError:
        fail(INVALID_SERVER_URL, ExitCode.INVALID_INPUT)
    except httpx.RequestError:
        fail(
            "ARGUS server unavailable. Check the server URL and network connection.",
            ExitCode.SERVER_UNAVAILABLE,
        )

    data = response_body(response)
    report_problem(response, data)
    if response.status_code in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
        fail("ARGUS server denied access to readiness.", ExitCode.AUTHORIZATION)
    if response.status_code not in (HTTPStatus.OK, HTTPStatus.SERVICE_UNAVAILABLE):
        fail(
            f"ARGUS server unavailable. Readiness returned HTTP {response.status_code}.",
            ExitCode.SERVER_UNAVAILABLE,
        )
    if data is None or not isinstance(components := data.get("components"), dict):
        fail(
            f"ARGUS server unavailable. Invalid readiness response (HTTP {response.status_code}).",
            ExitCode.SERVER_UNAVAILABLE,
        )

    table = Table("Component", "Status", header_style="bold cyan")
    for component, state in components.items():
        value = terminal_text(state) if isinstance(state, str) else "unreadable"
        table.add_row(terminal_text(component), value)
    try:
        render(data, table, output or options.output, no_color or options.no_color)
    except ValueError, RecursionError:
        fail(
            "ARGUS server unavailable. Invalid readiness response.",
            ExitCode.SERVER_UNAVAILABLE,
        )
    if response.status_code == HTTPStatus.SERVICE_UNAVAILABLE:
        fail(
            "ARGUS server is not ready. See component health in the result.",
            ExitCode.SERVER_UNAVAILABLE,
        )


def run() -> None:
    """Run the installed CLI and handle unexpected failures without a traceback."""
    try:
        app()
    except (Exception, SystemExit) as error:
        # Typer also uses 1 for framework aborts and broken pipes. No baseline command is a gate.
        if isinstance(error, SystemExit) and error.code != ExitCode.GATE_FAILED:
            raise
        typer.echo("ARGUS encountered an unexpected CLI error.", err=True)
        raise SystemExit(ExitCode.INTERNAL_ERROR) from None
