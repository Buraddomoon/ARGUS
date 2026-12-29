"""Exercise the command line with profiles and controlled HTTP responses."""

import json
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path

import httpx
import pytest
from argus_cli.app import app
from typer.testing import CliRunner

runner = CliRunner()
READY = {
    "status": "ok",
    "components": {"api": "ok", "worker": "ok", "runner": "disabled"},
}
type Handler = Callable[[httpx.Request], httpx.Response]
type InstallHandler = Callable[[Handler], None]


@pytest.fixture(autouse=True)
def isolated_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    for variable in ("ARGUS_PROFILE", "ARGUS_SERVER", "NO_COLOR", "FORCE_COLOR"):
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture
def profiles(tmp_path: Path) -> Path:
    config = tmp_path / ".config" / "argus" / "config.toml"
    config.parent.mkdir(parents=True)
    config.write_text(
        '[profiles.default]\nserver = "https://default.example"\n'
        '[profiles.lab]\nserver = "https://lab.example/argus/"\n',
        encoding="utf-8",
    )
    return config


@pytest.fixture
def mock_requests(monkeypatch: pytest.MonkeyPatch) -> Iterator[InstallHandler]:
    with ExitStack() as clients:

        def install(handler: Handler) -> None:
            client = clients.enter_context(
                httpx.Client(transport=httpx.MockTransport(handler))
            )
            monkeypatch.setattr(httpx, "get", client.get)

        yield install


@pytest.fixture
def server(mock_requests: InstallHandler) -> list[httpx.Request]:
    calls: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json=READY)

    mock_requests(handle)
    return calls


def test_version_defaults_to_json_without_a_tty() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert json.loads(result.stdout) == {
        "schema": "argus.cli/v1",
        "data": {"version": version("argus-cli")},
        "pagination": None,
        "warnings": [],
    }
    assert result.stderr == ""


def test_version_table_with_global_output() -> None:
    result = runner.invoke(app, ["--output", "table", "version"])
    assert result.exit_code == 0
    assert all(
        token in result.stdout
        for token in ("Name", "Version", "argus", version("argus-cli"))
    )


def test_status_json_preserves_readiness(server: list[httpx.Request]) -> None:
    result = runner.invoke(app, ["status", "--output", "json"])
    assert result.exit_code == 0
    assert json.loads(result.stdout) == {
        "schema": "argus.cli/v1",
        "data": READY,
        "pagination": None,
        "warnings": [],
    }
    assert result.stderr == ""
    assert len(server) == 1
    assert server[0].method == "GET"
    assert str(server[0].url) == "http://127.0.0.1:8080/health/ready"


@pytest.mark.parametrize(
    ("flags", "env", "colored"),
    [
        ([], {}, True),
        ([], {"NO_COLOR": "1"}, False),
        (["--no-color"], {}, False),
    ],
)
def test_status_table_color(
    server: list[httpx.Request], flags: list[str], env: dict[str, str], colored: bool
) -> None:
    result = runner.invoke(
        app,
        ["status", "--output", "table", *flags],
        env={"TERM": "xterm-256color", "TTY_COMPATIBLE": "1", **env},
        color=True,
    )
    assert result.exit_code == 0
    assert all(
        token in result.stdout
        for token in ("Component", "Status", "worker", "runner", "disabled")
    )
    assert ("\x1b[" in result.stdout) is colored
    assert len(server) == 1


@pytest.mark.parametrize(
    ("args", "env", "url"),
    [
        (["status"], {}, "https://default.example/health/ready"),
        (
            ["status"],
            {"ARGUS_PROFILE": "lab"},
            "https://lab.example/argus/health/ready",
        ),
        (["--profile", "lab", "status"], {}, "https://lab.example/argus/health/ready"),
        (
            ["status", "--profile", "default"],
            {"ARGUS_PROFILE": "lab"},
            "https://default.example/health/ready",
        ),
        (
            ["status"],
            {"ARGUS_SERVER": "https://ci.example"},
            "https://ci.example/health/ready",
        ),
    ],
)
def test_profile_selection(
    profiles: Path,
    server: list[httpx.Request],
    args: list[str],
    env: dict[str, str],
    url: str,
) -> None:
    assert runner.invoke(app, args, env=env).exit_code == 0
    assert [str(request.url) for request in server] == [url]


def test_unknown_profile_is_usage_error(
    profiles: Path, server: list[httpx.Request]
) -> None:
    result = runner.invoke(app, ["status", "--profile", "missing"])
    assert result.exit_code == 2
    assert "Unknown ARGUS profile 'missing'" in result.stderr
    assert server == []


def test_invalid_toml_is_invalid_input(
    profiles: Path, server: list[httpx.Request]
) -> None:
    profiles.write_text("[profiles.broken", encoding="utf-8")
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 6
    assert "valid TOML configuration" in result.stderr
    assert server == []


@pytest.mark.parametrize(
    "server_url",
    ["file:///tmp/argus", "http://example.com:65536", "https://example.com?"],
)
def test_invalid_server_url_is_invalid_input(
    server: list[httpx.Request], server_url: str
) -> None:
    result = runner.invoke(app, ["status"], env={"ARGUS_SERVER": server_url})
    assert result.exit_code == 6
    assert "valid HTTP or HTTPS server URL" in result.stderr
    assert server == []


def test_unreachable_server_returns_exit_five(mock_requests: InstallHandler) -> None:
    def disconnected(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    mock_requests(disconnected)
    result = runner.invoke(app, ["status", "--output", "json"])
    assert result.exit_code == 5
    assert "ARGUS server unavailable" in result.stderr
    assert result.stdout == ""


def test_unready_server_keeps_problem_details(mock_requests: InstallHandler) -> None:
    body = {
        "status": 503,
        "title": "Service Unavailable",
        "detail": "An essential component is down.",
        "components": {"api": "ok", "worker": "down"},
    }
    mock_requests(lambda _: httpx.Response(503, json=body))
    result = runner.invoke(app, ["status", "--output", "json"])
    assert result.exit_code == 5
    assert "server is not ready" in result.stderr
    assert json.loads(result.stdout)["data"] == body


@pytest.mark.parametrize(
    ("status", "exit_code"), [(401, 4), (403, 4), (502, 5), (200, 5)]
)
def test_non_readiness_response(
    mock_requests: InstallHandler,
    status: int,
    exit_code: int,
) -> None:
    mock_requests(lambda _: httpx.Response(status, text="Proxy response"))
    result = runner.invoke(app, ["status"])
    assert result.exit_code == exit_code
    assert result.stdout == ""
    assert "ARGUS server" in result.stderr
