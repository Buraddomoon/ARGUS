"""HTTP checks from the edge and backend of a disposable Compose project."""

import json
from collections.abc import Iterator
from os import environ
from pathlib import Path
from secrets import token_urlsafe
from subprocess import check_output
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.integration

HTTP_PROBE = """
import json
import sys
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

client = build_opener(ProxyHandler({}))
for url in sys.argv[1:]:
    try:
        response = client.open(url, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        print(json.dumps([response.status, response.headers.get_content_type(), response.read().decode()]))
"""


class Stack:
    def __init__(self) -> None:
        self.project = f"argus-api-test-{uuid4().hex[:12]}"
        self.env = {
            **environ,
            "POSTGRES_DB": "argus",
            "POSTGRES_USER": "argus",
            "POSTGRES_PASSWORD": token_urlsafe(24),
            "ARGUS_DATABASE_URL": "",
            "ARGUS_REDIS_URL": "",
            "ARGUS_WEB_ORIGIN": "",
        }

    def compose(self, *args: str) -> str:
        return check_output(
            [
                "docker",
                "compose",
                "--project-directory",
                ".",
                "--env-file",
                ".env.example",
                "-f",
                "infra/compose.yml",
                "-f",
                "tests/integration/compose.api-tls.yml",
                "--profile",
                "core",
                "-p",
                self.project,
                *args,
            ],
            cwd=ROOT,
            env=self.env,
            text=True,
            timeout=240,
        ).strip()

    def probe(self, network: str, code: str, *args: str) -> str:
        return check_output(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                f"{self.project}_{network}",
                "--entrypoint",
                "python",
                f"{self.project}-api",
                "-c",
                code,
                *args,
            ],
            cwd=ROOT,
            text=True,
            timeout=30,
        ).strip()


@pytest.fixture(scope="module")
def stack() -> Iterator[Stack]:
    if environ.get("ARGUS_TEST_API_COMPOSE") != "1":
        pytest.skip(
            "Set ARGUS_TEST_API_COMPOSE=1 to run the disposable Compose HTTP test."
        )
    stack = Stack()
    try:
        stack.compose("up", "--build", "--wait", "--wait-timeout", "90")
        yield stack
    finally:
        stack.compose("down", "--volumes", "--rmi", "local")


def test_caddy_routes_and_internal_metrics(stack: Stack) -> None:
    web = "http://web:8080"
    live, ready, metrics, meta = map(
        json.loads,
        stack.probe(
            "edge",
            HTTP_PROBE,
            f"{web}/health/live",
            f"{web}/health/ready",
            f"{web}/metrics",
            f"{web}/api/v1/meta",
        ).splitlines(),
    )
    assert live[:2] == [200, "application/json"]
    assert ready[:2] == [503, "application/problem+json"]
    problem = json.loads(ready[2])
    assert problem["type"] == "urn:uuid:03f4343a-438a-4774-ad2f-341423a6c73c"
    assert {
        key: problem["components"][key]
        for key in ("api", "postgres", "redis", "worker")
    } == {
        "api": "ok",
        "postgres": "ok",
        "redis": "ok",
        "worker": "down",
    }
    assert metrics[0] == 404
    assert meta[:2] == [200, "application/json"]

    assert (
        stack.compose(
            "exec",
            "-T",
            "redis",
            "redis-cli",
            "SET",
            "argus:worker:heartbeat",
            "test",
            "EX",
            "30",
        )
        == "OK"
    )
    ready = json.loads(stack.probe("edge", HTTP_PROBE, f"{web}/health/ready"))
    assert ready[0] == 200
    components = json.loads(ready[2])["components"]
    assert components["worker"] == "ok"
    assert all(components[name] == "disabled" for name in ("runner", "dast", "smtp"))

    status, _, metrics_body = json.loads(
        stack.probe("backend", HTTP_PROBE, "http://api:8000/metrics")
    )
    assert status == 200
    assert (
        'argus_http_requests_total{method="GET",route="/health/live",status="200"}'
        in metrics_body
    )

    api_id = stack.compose("ps", "-q", "api")
    backend_ip = check_output(
        [
            "docker",
            "inspect",
            "-f",
            "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}",
            api_id,
        ],
        text=True,
        timeout=10,
    ).strip()
    assert backend_ip
    stack.probe(
        "edge",
        """
import socket
import sys

for host in ('api', sys.argv[1]):
    try:
        with socket.create_connection((host, 8000), timeout=2):
            raise AssertionError(f'edge connected directly to the API via {host}')
    except OSError:
        pass
""",
        backend_ip,
    )
    print(
        "Caddy live 200, ready 503 without heartbeat and 200 with heartbeat, meta 200"
    )
    print("Edge metrics 404 and direct API connection blocked. Backend metrics 200.")


def test_caddy_hsts_uses_tls_connection(stack: Stack) -> None:
    root_certificate = stack.compose(
        "exec", "-T", "web", "cat", "/data/caddy/pki/authorities/local/root.crt"
    )
    observed = stack.probe(
        "edge",
        """
import json
import ssl
import sys
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

context = ssl.create_default_context(cadata=sys.argv[1])
client = build_opener(ProxyHandler({}), HTTPSHandler(context=context))
for scheme, port, forwarded in (('https', 8443, 'http'), ('http', 8080, 'https')):
    request = Request(f'{scheme}://web:{port}/health/live', headers={'X-Forwarded-Proto': forwarded})
    with client.open(request, timeout=5) as response:
        print(json.dumps([response.status, response.headers.get_all('Strict-Transport-Security')]))
""",
        root_certificate,
    )
    tls, plain = map(json.loads, observed.splitlines())
    assert tls == [200, ["max-age=31536000"]]
    assert plain == [200, None]
    print(
        "Caddy served HSTS over verified TLS and omitted it over HTTP despite forwarded headers."
    )
