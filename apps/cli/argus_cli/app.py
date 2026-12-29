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

from argus_cli.config import ConfigError, UnknownProfile, readiness_url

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


class Output(StrEnum):
    TABLE = "table"
    JSON = "json"


OutputOption = Annotated[Output | None, typer.Option(help="Result format.")]
ProfileOption = Annotated[str | None, typer.Option(help="Server profile.")]
NoColorOption = Annotated[bool, typer.Option("--no-color", help="Disable color.")]


@dataclass(frozen=True)
class Options:
    profile: str
    output: Output | None
    no_color: bool


@app.callback()
def main(
    ctx: typer.Context,
    profile: Annotated[
        str, typer.Option(envvar="ARGUS_PROFILE", help="Server profile.")
    ] = "default",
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
                }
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
        url = readiness_url(profile or options.profile)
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
    except httpx.RequestError:
        fail(
            "ARGUS server unavailable. Check the server URL and network connection.",
            ExitCode.SERVER_UNAVAILABLE,
        )

    if response.status_code in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
        fail("ARGUS server denied access to readiness.", ExitCode.AUTHORIZATION)
    if response.status_code not in (HTTPStatus.OK, HTTPStatus.SERVICE_UNAVAILABLE):
        fail(
            f"ARGUS server unavailable. Readiness returned HTTP {response.status_code}.",
            ExitCode.SERVER_UNAVAILABLE,
        )
    try:
        data: object = response.json()
    except ValueError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("components"), dict):
        fail(
            f"ARGUS server unavailable. Invalid readiness response (HTTP {response.status_code}).",
            ExitCode.SERVER_UNAVAILABLE,
        )

    table = Table("Component", "Status", header_style="bold cyan")
    for component, state in data["components"].items():
        if isinstance(state, str):
            name = "".join(
                character for character in component if character.isprintable()
            )
            value = "".join(character for character in state if character.isprintable())
            table.add_row(name, value)
    render(data, table, output or options.output, no_color or options.no_color)
    if response.status_code == HTTPStatus.SERVICE_UNAVAILABLE:
        fail(
            "ARGUS server is not ready. See component health in the result.",
            ExitCode.SERVER_UNAVAILABLE,
        )
