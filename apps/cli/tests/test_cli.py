"""Exercise the command line with profiles and controlled HTTP responses."""

import json
import sys
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path

import httpx
import pytest
from argus_cli import app as cli
from typer.testing import CliRunner

app = cli.app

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
        (
            ["--profile", "lab", "status"],
            {"ARGUS_SERVER": "https://ci.example", "ARGUS_PROFILE": "default"},
            "https://lab.example/argus/health/ready",
        ),
        (
            ["--profile", "lab", "status", "--profile", "default"],
            {"ARGUS_SERVER": "https://ci.example", "ARGUS_PROFILE": "lab"},
            "https://default.example/health/ready",
        ),
        (
            ["status"],
            {"ARGUS_SERVER": "https://ci.example", "ARGUS_PROFILE": "lab"},
            "https://ci.example/health/ready",
        ),
        (
            ["status"],
            {"ARGUS_SERVER": "http://argus.example."},
            "http://argus.example./health/ready",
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


@pytest.mark.parametrize(
    "args", [["--profile", "missing", "status"], ["status", "--profile", "missing"]]
)
def test_unknown_explicit_profile_is_usage_error(
    profiles: Path, server: list[httpx.Request], args: list[str]
) -> None:
    result = runner.invoke(app, args, env={"ARGUS_SERVER": "https://ci.example"})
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
    [
        "file:///tmp/argus",
        "http://example.com:65536",
        "https://example.com?",
        f"http://{'a' * 70}.example",
        "http://xn--a",
        "http://a..b",
        "http://.argus.example",
        "http://argus.example..",
    ],
)
def test_invalid_server_url_is_invalid_input(
    server: list[httpx.Request], server_url: str
) -> None:
    result = runner.invoke(app, ["status"], env={"ARGUS_SERVER": server_url})
    assert result.exit_code == 6
    assert "valid HTTP or HTTPS server URL" in result.stderr
    assert server == []


def test_profile_url_with_empty_host_label_is_invalid(
    profiles: Path, server: list[httpx.Request]
) -> None:
    profiles.write_text('[profiles.lab]\nserver = "http://a..b"\n', encoding="utf-8")
    result = runner.invoke(app, ["status", "--profile", "lab"])
    assert result.exit_code == 6
    assert "valid HTTP or HTTPS server URL" in result.stderr
    assert server == []


def test_unavailable_home_is_invalid_input(
    server: list[httpx.Request], monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing_home() -> Path:
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr(Path, "home", missing_home)
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 6
    assert "Cannot determine the home directory" in result.stderr
    assert server == []


def test_unreachable_server_returns_exit_five(mock_requests: InstallHandler) -> None:
    def disconnected(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    mock_requests(disconnected)
    result = runner.invoke(app, ["status", "--output", "json"])
    assert result.exit_code == 5
    assert "ARGUS server unavailable" in result.stderr
    assert result.stdout == ""


def test_request_hostname_encoding_error_is_invalid_input(
    mock_requests: InstallHandler,
) -> None:
    def invalid_hostname(_: httpx.Request) -> httpx.Response:
        raise UnicodeError("hostname encoding failed")

    mock_requests(invalid_hostname)
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 6
    assert "valid HTTP or HTTPS server URL" in result.stderr
    assert result.stdout == ""


def test_unready_server_keeps_problem_details(mock_requests: InstallHandler) -> None:
    body = {
        "type": "about:blank",
        "status": 503,
        "title": "Service Unavailable",
        "detail": "An essential component is down.",
        "instance": "urn:uuid:test-request",
        "request_id": "test-request",
        "components": {"api": "ok", "worker": "down"},
        "retry_after_seconds": 5,
    }
    mock_requests(
        lambda _: httpx.Response(
            503, headers={"Content-Type": "application/problem+json"}, json=body
        )
    )
    result = runner.invoke(app, ["status", "--output", "json"])
    assert result.exit_code == 5
    assert "server is not ready" in result.stderr
    assert "request_id=test-request" in result.stderr
    assert json.loads(result.stdout)["data"] == body


@pytest.mark.parametrize(("status", "exit_code"), [(401, 4), (403, 4), (500, 5)])
def test_problem_details_are_safe_and_visible_on_stderr(
    mock_requests: InstallHandler, status: int, exit_code: int
) -> None:
    mock_requests(
        lambda _: httpx.Response(
            status,
            headers={"Content-Type": "application/problem+json; charset=utf-8"},
            json={
                "type": "about:blank",
                "title": "Readiness\x1b failed",
                "status": status,
                "detail": "Try\r\n again.",
                "instance": "urn:uuid:test-request",
                "request_id": "request-\x00abc",
            },
        )
    )
    result = runner.invoke(app, ["status", "--output", "json"])
    assert result.exit_code == exit_code
    assert result.stdout == ""
    assert result.stderr.splitlines()[:3] == [
        "title=Readiness failed",
        "detail=Try again.",
        "request_id=request-abc",
    ]


@pytest.mark.parametrize("fails_during", ["decode", "render"])
def test_readiness_handles_json_recursion_errors(
    mock_requests: InstallHandler, monkeypatch: pytest.MonkeyPatch, fails_during: str
) -> None:
    def raise_recursion_error(*args: object, **kwargs: object) -> None:
        raise RecursionError

    # The JSON nesting limit depends on the interpreter and available stack.
    if fails_during == "decode":
        monkeypatch.setattr(httpx.Response, "json", raise_recursion_error)
    else:
        monkeypatch.setattr(cli, "render", raise_recursion_error)
    mock_requests(lambda _: httpx.Response(200, json=READY))

    result = runner.invoke(app, ["status", "--output", "json"])

    assert result.exit_code == 5
    assert result.stdout == ""
    assert "Invalid readiness response" in result.stderr


@pytest.mark.parametrize("state", [1, "unknown"])
def test_status_rejects_component_state_outside_the_contract(
    mock_requests: InstallHandler,
    state: object,
) -> None:
    mock_requests(
        lambda _: httpx.Response(
            200, json={"status": "ok", "components": {"api": state}}
        )
    )
    result = runner.invoke(app, ["status", "--output", "json"])
    assert result.exit_code == 5
    assert result.stdout == ""
    assert "Invalid readiness response (HTTP 200)" in result.stderr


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


@pytest.mark.parametrize("error_type", [RuntimeError, EOFError])
def test_entrypoint_handles_unexpected_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    error_type: type[Exception],
) -> None:
    def broken_version(_: str) -> str:
        raise error_type("private exception detail")

    monkeypatch.setattr(cli, "package_version", broken_version)
    monkeypatch.setattr(sys, "argv", ["argus", "version"])
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    with pytest.raises(SystemExit) as error:
        cli.run()
    assert error.value.code == 70
    captured = capsys.readouterr()
    assert "ARGUS encountered an unexpected CLI error." in captured.err
    assert "Traceback" not in captured.err
    assert "private exception detail" not in captured.err
