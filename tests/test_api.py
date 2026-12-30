import json
from importlib.metadata import version
from pathlib import Path
from subprocess import run
from sys import executable
from unittest.mock import create_autospec
from uuid import UUID

import pytest
from argus_server.app import create_app
from argus_server.observability import redact_event
from argus_server.queues import WORKER_HEARTBEAT_KEY
from argus_server.settings import Settings
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
from redis import Redis
from redis.exceptions import ConnectionError
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError


def test_unhandled_error_is_safe_and_correlated(
    capsys: pytest.CaptureFixture[str],
) -> None:
    app = create_app()

    @app.get("/error/{value}")
    def fail(value: str) -> None:
        raise RuntimeError(f"private-exception-message: {value}")

    with TestClient(app) as client:
        response = client.get(
            "/error/private-path?token=private-query",
            headers={
                "Cookie": "session=private-cookie",
                "Authorization": "Bearer private-authorization",
                "X-Request-ID": "untrusted-request-id",
            },
        )

    request_id = response.headers["x-request-id"]
    assert UUID(request_id).version == 4
    assert response.status_code == 500
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "urn:uuid:da43b7bb-9588-482b-9b81-8ce96202107f",
        "title": "Internal Server Error",
        "status": 500,
        "detail": "An unexpected error prevented the request from completing.",
        "instance": f"urn:uuid:{request_id}",
        "request_id": request_id,
    }
    stdout, stderr = capsys.readouterr()
    assert "private-exception-message" not in response.text
    assert "private-path" not in response.text
    assert all(
        value not in stdout.lower()
        for value in (
            "cookie",
            "authorization",
            "private-",
            "untrusted-request-id",
        )
    )
    assert stderr == ""
    diagnostic, log = map(json.loads, stdout.splitlines())
    assert diagnostic["event"] == "unhandled_http_exception"
    assert diagnostic["request_id"] == request_id
    assert diagnostic["exception_type"] == "RuntimeError"
    assert diagnostic["stack"][-1] == {
        "file": Path(__file__).name,
        "line": fail.__code__.co_firstlineno + 2,
        "function": "fail",
    }
    assert log["request_id"] == request_id
    assert log["route"] == "/error/{value}"
    assert log["status"] == 500


def test_log_processor_redacts_sensitive_key_parts_and_keeps_correlation() -> None:
    event = {
        "headers": {
            "Authorization": "synthetic-header",
            "Set-Cookie": "synthetic-cookie",
        },
        "records": [
            {
                "client_secret": "synthetic",
                "session_id": "synthetic",
                "csrf_token": "synthetic",
                "user_password": "synthetic",
                "x_api_key": "synthetic",
                "email": "synthetic",
                "clientSecret": "synthetic",
            }
        ],
        "request_id": "req-1",
        "job_id": "job-2",
        "scan_id": "scan-3",
        "status": 200,
    }
    assert redact_event(None, "info", event) == {
        "headers": {"Authorization": "[redacted]", "Set-Cookie": "[redacted]"},
        "records": [
            {
                "client_secret": "[redacted]",
                "session_id": "[redacted]",
                "csrf_token": "[redacted]",
                "user_password": "[redacted]",
                "x_api_key": "[redacted]",
                "email": "[redacted]",
                "clientSecret": "[redacted]",
            }
        ],
        "request_id": "req-1",
        "job_id": "job-2",
        "scan_id": "scan-3",
        "status": 200,
    }


@pytest.mark.parametrize(
    "text",
    [
        "Bearer synthetic-token",
        "token=Bearer synthetic-token",
        "request.Authorization: Bearer synthetic-token",
        "Cookie: session=synthetic-cookie",
        "request.Cookie: preference=synthetic-cookie; theme=synthetic-cookie",
        "password=synthetic-password",
        "password: synthetic-password",
        'csrf_token="synthetic value"',
        "postgresql+psycopg://synthetic-user:synthetic-password@postgres/argus",
        "database_url=postgresql+psycopg://synthetic-user:synthetic&password@postgres/argus",
        "ghp_redactionCanary",
        "password=ghp_redactionCanary+synthetic-suffix",
        "glpat-redactionCanary",
        "someone@example.test",
    ],
)
def test_log_processor_redacts_credential_and_pii_patterns(text: str) -> None:
    assert redact_event(None, "info", {"event": f"Received {text}"}) == {
        "event": "Received [redacted]"
    }


def test_log_processor_keeps_nonsensitive_colon_assignments() -> None:
    assert redact_event(
        None,
        "info",
        {
            "event": 'status: 200, password: "synthetic \\"secret\\" value", request_id: req-1',
        },
    ) == {"event": "status: 200, [redacted], request_id: req-1"}


def test_log_processor_redacts_json_assignments_and_keeps_safe_fields() -> None:
    text = json.dumps(
        {
            "status": 200,
            "password": "synthetic-first",
            "clientSecret": 'a "quoted" secret\\',
            "session_id": {"value": "synthetic-object", "list": ["synthetic-list"]},
            "request_id": "req-1",
        }
    )
    redacted = redact_event(None, "info", {"event": f"Received {text}"})["event"]
    assert json.loads(redacted.removeprefix("Received ")) == {
        "status": 200,
        "password": "[redacted]",
        "clientSecret": "[redacted]",
        "session_id": "[redacted]",
        "request_id": "req-1",
    }


def test_log_processor_redacts_long_text_with_a_secret_at_the_end() -> None:
    # Isolate a performance regression so it cannot hang the suite. The generous
    # deadline catches quadratic matching without comparing machine timings.
    run(
        [
            executable,
            "-c",
            """
from argus_server.observability import redact_event

for shape in ('a', 'aB', 'Token-', 'a.b-', 'a=', 'a@', 'a://'):
    long_text = shape * (50_000 // len(shape) + 1)
    assert redact_event(None, 'info', {'event': long_text}) == {'event': long_text}, shape
    text = f'{long_text} status: 200 password: "synthetic-final-value"'
    expected = f'{long_text} status: 200 [redacted]'
    assert redact_event(None, 'info', {'event': text}) == {'event': expected}, shape
""",
        ],
        check=True,
        timeout=20,
    )


def test_http_errors_preserve_protocol_headers_and_hide_input() -> None:
    app = create_app()

    @app.get("/authentication")
    def authenticate() -> None:
        raise HTTPException(
            401, "private detail", headers={"WWW-Authenticate": "Bearer"}
        )

    @app.get("/numbers/{value}")
    def number(value: int) -> int:
        return value

    with TestClient(app) as client:
        unauthorized = client.get("/authentication")
        missing = client.get("/private-path")
        method = client.post("/api/v1/meta")
        invalid = client.get("/numbers/private-value")

    assert unauthorized.status_code == 401
    assert unauthorized.headers["www-authenticate"] == "Bearer"
    assert (
        unauthorized.json()["type"] == "urn:uuid:bb3e6948-a1aa-41b9-a5de-6c83ff312bd8"
    )
    assert missing.json()["type"] == "urn:uuid:60f9982f-7bc5-436b-b588-1bffd17ccdab"
    assert method.status_code == 405
    assert method.headers["allow"] == "GET"
    assert invalid.status_code == 422
    assert invalid.headers["content-type"] == "application/problem+json"
    assert all(
        "private" not in response.text for response in (unauthorized, missing, invalid)
    )


def test_security_headers_and_single_web_origin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ARGUS_WEB_ORIGIN", "https://web.example.test")
    app = create_app()
    with TestClient(app, base_url="https://api.example.test") as client:
        response = client.get(
            "/health/live", headers={"Origin": "https://web.example.test"}
        )
        other = client.get(
            "/health/live", headers={"Origin": "https://other.example.test"}
        )
        preflight = client.options(
            "/api/v1/meta",
            headers={
                "Origin": "https://web.example.test",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization",
            },
        )
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["strict-transport-security"] == "max-age=31536000"
    assert response.headers["access-control-allow-origin"] == "https://web.example.test"
    assert "access-control-allow-origin" not in other.headers
    assert preflight.status_code == 200

    with TestClient(app) as client:
        assert "strict-transport-security" not in client.get("/health/live").headers


def test_settings_prefer_environment_over_secret_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ARGUS_SECRETS_DIR", str(tmp_path))
    monkeypatch.delenv("ARGUS_POSTGRES_PASSWORD", raising=False)
    monkeypatch.delenv("ARGUS_DATABASE_URL", raising=False)
    (tmp_path / "ARGUS_POSTGRES_PASSWORD").write_text(
        "local@pass:word", encoding="utf-8"
    )
    assert Settings().postgres_url().password == "local@pass:word"
    monkeypatch.setenv("ARGUS_POSTGRES_PASSWORD", "environment-value")
    assert Settings().postgres_url().password == "environment-value"
    monkeypatch.setenv("ARGUS_WEB_ORIGIN", "https://web.example.test/path")
    with pytest.raises(ValidationError, match="only scheme, host and port"):
        Settings()


def test_metadata_schema_and_metrics() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/meta")
        schema = client.get("/api/v1/openapi.json").json()
        metrics = client.get("/metrics")

    assert response.json() == {
        "api_version": "v1",
        "server_version": version("argus-server"),
        "supported_bundle_formats": [1],
    }
    assert (
        "application/problem+json"
        in schema["paths"]["/api/v1/meta"]["get"]["responses"]["500"]["content"]
    )
    assert (
        "application/problem+json"
        in schema["paths"]["/health/ready"]["get"]["responses"]["503"]["content"]
    )
    assert "/metrics" not in schema["paths"]
    assert (
        'argus_http_requests_total{method="GET",route="/api/v1/meta",status="200"} 1.0'
        in metrics.text
    )
    assert "argus_http_request_duration_seconds_bucket" in metrics.text


@pytest.mark.parametrize(
    ("postgres_up", "redis_up", "worker_up"),
    [(True, True, True), (True, True, False), (False, False, False)],
)
def test_readiness_reports_dependency_status(
    postgres_up: bool, redis_up: bool, worker_up: bool
) -> None:
    app = create_app()
    with TestClient(app) as client:
        database = create_autospec(Engine, instance=True)
        redis = create_autospec(Redis, instance=True)
        if not postgres_up:
            database.connect.side_effect = SQLAlchemyError("database is unavailable")
        if redis_up:
            redis.exists.return_value = int(worker_up)
        else:
            redis.exists.side_effect = ConnectionError("Redis is unavailable")
        app.state.database = database
        app.state.redis = redis

        response = client.get("/health/ready")

    assert response.status_code == (
        200 if postgres_up and redis_up and worker_up else 503
    )
    components = response.json()["components"]
    assert components["api"] == "ok"
    assert components["postgres"] == ("ok" if postgres_up else "down")
    assert components["redis"] == ("ok" if redis_up else "down")
    assert components["worker"] == ("ok" if worker_up else "down")
    assert components["runner"] == "disabled"
    redis.exists.assert_called_once_with(WORKER_HEARTBEAT_KEY)
