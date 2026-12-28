import json
from importlib.metadata import version
from pathlib import Path
from uuid import UUID

import pytest
from argus_server.app import create_app
from argus_server.observability import redact_event
from argus_server.settings import Settings
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_unhandled_error_is_safe_and_correlated(
    capsys: pytest.CaptureFixture[str],
) -> None:
    app = create_app()

    @app.get("/error/{value}")
    def fail(value: str) -> None:
        raise RuntimeError(value)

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
    assert all(
        value not in stdout.lower() for value in ("cookie", "authorization", "private-")
    )
    assert stderr == ""
    log = json.loads(stdout)
    assert log["request_id"] == request_id
    assert log["route"] == "/error/{value}"
    assert log["status"] == 500


def test_log_processor_redacts_nested_keys_and_credential_patterns() -> None:
    event = {
        "headers": {
            "Authorization": "synthetic-header",
            "Set-Cookie": "synthetic-cookie",
        },
        "records": ["Bearer synthetic-token", "Cookie: session=synthetic-cookie"],
        "status": 200,
    }
    assert redact_event(None, "info", event) == {
        "headers": {"Authorization": "[redacted]", "Set-Cookie": "[redacted]"},
        "records": ["[redacted]", "[redacted]"],
        "status": 200,
    }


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
