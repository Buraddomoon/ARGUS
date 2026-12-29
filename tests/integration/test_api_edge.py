"""HTTP checks from the edge and backend of a disposable Compose project."""

import json
from collections.abc import Iterator
from datetime import datetime
from os import environ
from pathlib import Path
from secrets import token_urlsafe
from subprocess import check_output
from time import monotonic, sleep, time
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.integration
READY_URL = "http://web:8080/health/ready"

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

    def api_python(self, code: str, *args: str) -> str:
        return self.compose("exec", "-T", "api", "python", "-c", code, *args)

    def wait_for_worker(self, expected: str, timeout: float) -> float:
        started = time()
        result = self.api_python(
            """
import json
import sys
from time import monotonic, sleep, time
from urllib.error import HTTPError
from urllib.request import urlopen

expected = sys.argv[1]
deadline = monotonic() + float(sys.argv[2])
while monotonic() < deadline:
    try:
        response = urlopen("http://127.0.0.1:8000/health/ready", timeout=3)
    except HTTPError as error:
        response = error
    with response:
        body = json.load(response)
        components = body["components"]
        assert all(components[name] == "ok" for name in ("api", "postgres", "redis"))
        if components["worker"] == expected:
            print(json.dumps([time(), response.status, response.headers.get_content_type(), body]))
            break
    sleep(0.1)
else:
    raise AssertionError(f"Worker never became {expected}")
""",
            expected,
            str(timeout),
        )
        observed, status, media_type, body = json.loads(result)
        if expected == "down":
            assert (status, media_type) == (503, "application/problem+json")
            assert body["type"] == "urn:uuid:03f4343a-438a-4774-ad2f-341423a6c73c"
        else:
            assert (status, media_type) == (200, "application/json")
        elapsed: float = observed - started
        assert 0 <= elapsed <= timeout
        return elapsed


@pytest.fixture(scope="module")
def stack() -> Iterator[Stack]:
    if environ.get("ARGUS_TEST_API_COMPOSE") != "1":
        pytest.skip(
            "Set ARGUS_TEST_API_COMPOSE=1 to run the disposable Compose HTTP test."
        )
    stack = Stack()
    try:
        stack.compose("up", "--build", "--wait", "--wait-timeout", "90")
        stack.wait_for_worker("ok", 15)
        yield stack
    finally:
        stack.compose("down", "--volumes")
        for service in ("api", "web"):
            image = f"{stack.project}-{service}"
            if check_output(["docker", "image", "ls", "-q", image], timeout=30).strip():
                check_output(["docker", "image", "rm", image], timeout=30)


def test_caddy_routes_and_internal_metrics(stack: Stack) -> None:
    web = "http://web:8080"
    live, ready, metrics, meta = map(
        json.loads,
        stack.probe(
            "edge",
            HTTP_PROBE,
            f"{web}/health/live",
            READY_URL,
            f"{web}/metrics",
            f"{web}/api/v1/meta",
        ).splitlines(),
    )
    assert live[:2] == [200, "application/json"]
    assert ready[:2] == [200, "application/json"]
    components = json.loads(ready[2])["components"]
    assert components["worker"] == "ok"
    assert all(components[name] == "disabled" for name in ("runner", "dast", "smtp"))
    assert metrics[0] == 404
    assert meta[:2] == [200, "application/json"]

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
    print("Caddy live 200, ready 200 with the running worker, meta 200.")
    print("Edge metrics 404 and direct API connection blocked. Backend metrics 200.")


def test_caddy_sets_security_headers_on_its_own_responses(stack: Stack) -> None:
    observed = stack.probe(
        "edge",
        """
import json
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

client = build_opener(ProxyHandler({}))
for path in ("/status", "/_assets/inter-OFL.txt", "/_assets/missing.woff2", "/metrics", "/health/live", "/api/v1/meta"):
    try:
        response = client.open(Request(f"http://web:8080{path}", method="HEAD" if path == "/status" else "GET"), timeout=5)
    except HTTPError as error:
        response = error
    with response:
        print(json.dumps([response.status, response.headers.get_all("Content-Security-Policy"),
                          response.headers.get_all("X-Content-Type-Options"),
                          response.headers.get_all("Referrer-Policy")]))
""",
    )
    web_csp = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    )
    api_csp = "default-src 'none'; frame-ancestors 'none'"
    assert list(map(json.loads, observed.splitlines())) == [
        [status, [policy], ["nosniff"], ["no-referrer"]]
        for status, policy in (
            (200, web_csp),
            (200, web_csp),
            (404, web_csp),
            (404, web_csp),
            (200, api_csp),
            (200, api_csp),
        )
    ]
    print(
        "Caddy HTML, asset and 404 headers matched policy; API headers appeared once."
    )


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


def test_rq_worker_and_cron(stack: Stack) -> None:
    print(
        stack.api_python(
            """
from datetime import datetime
from operator import add
from time import monotonic, sleep
from urllib.request import urlopen

from prometheus_client.parser import text_string_to_metric_families
from redis import Redis
from rq import Queue, Worker
from rq.cron import get_cron_job_ids
from rq.job import Job, JobStatus

from argus_server.cron import QUEUE_HEARTBEAT_JOB
from argus_server.queues import WORKER_HEARTBEAT_KEY
from argus_server.settings import Settings

def wait_until(check, timeout):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        if value := check():
            return value
        sleep(0.2)
    raise AssertionError(f"Condition failed after {timeout} s")

with Redis.from_url(str(Settings().redis_url)) as redis:
    workers = Worker.all(connection=redis)
    assert len(workers) == 1
    assert workers[0].queue_names() == [
        "scans", "imports", "intel", "risk", "notify", "reports", "default",
    ]
    cron_ids = wait_until(lambda: get_cron_job_ids(QUEUE_HEARTBEAT_JOB, redis), 10)
    probe = Job.fetch(cron_ids[0], connection=redis)
    assert probe.origin == "default"
    wait_until(lambda: probe.get_status() == JobStatus.FINISHED, 10)
    assert datetime.fromisoformat(probe.return_value()).utcoffset().total_seconds() == 0
    print("rq cron scheduled the default-queue heartbeat job and RQ stored its UTC result.")

    queue = Queue("default", connection=redis)
    busy = queue.enqueue(sleep, 22, job_timeout=35)
    wait_until(lambda: busy.get_status() == JobStatus.STARTED, 5)
    queued = queue.enqueue(add, 20, 22)
    before = redis.get(WORKER_HEARTBEAT_KEY)
    assert before is not None
    assert 0 < redis.pttl(WORKER_HEARTBEAT_KEY) <= 30_000

    def check_busy_heartbeat():
        assert busy.get_status() == JobStatus.STARTED
        with urlopen("http://api:8000/health/ready", timeout=3) as response:
            assert response.status == 200
        pulse = redis.get(WORKER_HEARTBEAT_KEY)
        assert pulse is not None
        return pulse != before

    started = monotonic()
    wait_until(check_busy_heartbeat, 15)
    refreshed_after = monotonic() - started
    with urlopen("http://api:8000/metrics", timeout=3) as response:
        samples = text_string_to_metric_families(response.read().decode())
        lag = next(s.value for m in samples for s in m.samples
                   if s.name == "argus_queue_wait_seconds" and s.labels == {"queue": "default"})
    assert queued.get_status() == JobStatus.QUEUED
    assert lag > 0
    print(f"Busy worker refreshed after {refreshed_after:.1f} s. Readiness stayed 200 "
          f"with a queued job waiting {lag:.1f} s.")

    wait_until(lambda: queued.get_status() == JobStatus.FINISHED, 20)
    assert busy.get_status() == JobStatus.FINISHED
    assert queued.return_value() == 42
    print("RQ recorded both jobs as finished and stored the queued test result 42.")
""",
        )
    )

    stack.compose("kill", "-s", "SIGKILL", "worker")
    down_after = stack.wait_for_worker("down", 30)
    stack.compose("start", "worker")
    recovered_after = stack.wait_for_worker("ok", 15)
    print(
        f"After worker kill, readiness returned 503 with worker down in {down_after:.1f} s. "
        f"After restart, readiness returned 200 in {recovered_after:.1f} s."
    )


def test_cron_recovers_after_redis_outage(stack: Stack) -> None:
    cron_id = stack.compose("ps", "-q", "cron")
    assert cron_id
    stack.compose("stop", "redis")
    # Keep Redis down past the real 60-second probe interval.
    sleep(63)
    started = time()
    stack.compose("start", "--wait", "--wait-timeout", "25", "redis")
    restored = stack.api_python(
        """
import sys
from time import monotonic, sleep, time

from redis import Redis
from rq.cron import get_cron_job_ids
from rq.job import Job, JobStatus

from argus_server.cron import QUEUE_HEARTBEAT_JOB
from argus_server.settings import Settings

since = float(sys.argv[1])
with Redis.from_url(str(Settings().redis_url)) as redis:
    deadline = monotonic() + 70
    while monotonic() < deadline:
        ids = get_cron_job_ids(QUEUE_HEARTBEAT_JOB, redis, end=0)
        if ids:
            probe = Job.fetch(ids[0], connection=redis)
            if (probe.enqueued_at.timestamp() >= since
                    and probe.get_status() == JobStatus.FINISHED):
                print(probe.id, f"{time() - since:.1f}")
                break
        sleep(0.2)
    else:
        raise AssertionError("No new cron probe finished after Redis returned")
""",
        str(started),
    )
    assert stack.compose("ps", "-q", "cron") == cron_id
    state, restarts = check_output(
        ["docker", "inspect", "-f", "{{.State.Running}} {{.RestartCount}}", cron_id],
        text=True,
        timeout=10,
    ).split()
    assert (state, restarts) == ("true", "0")
    probe_id, elapsed = restored.split()
    events = [
        json.loads(line)
        for line in stack.compose(
            "logs", "--no-log-prefix", "--no-color", "cron"
        ).splitlines()
    ]
    assert any(
        event["event"] == "cron_job_enqueued" and event.get("job_id") == probe_id
        for event in events
    )
    print(
        "Cron stayed running through a 63 s Redis outage. "
        f"A new cron probe completed {elapsed} s after Redis start."
    )


def test_delayed_retry_logs_redacted_child_failures(stack: Stack) -> None:
    canary = f"rq-child-{uuid4().hex}"
    job_id = stack.api_python(
        """
import sys
from time import monotonic, sleep

from redis import Redis
from rq import Queue, Retry
from rq.job import JobStatus

from argus_server.settings import Settings

with Redis.from_url(str(Settings().redis_url)) as redis:
    job = Queue("reports", connection=redis).enqueue(
        "builtins.int", f"private failure marker password={sys.argv[1]}",
        retry=Retry(max=1, interval=3),
    )
    seen = set()
    deadline = monotonic() + 25
    while monotonic() < deadline:
        status = job.get_status()
        seen.add(status)
        if status == JobStatus.FAILED:
            assert JobStatus.SCHEDULED in seen
            job.refresh()
            assert job.retries_left == 0
            print(job.id)
            break
        sleep(0.1)
    else:
        raise AssertionError("Job did not finish its delayed retry")
""",
        canary,
    )
    logs = stack.compose("logs", "--no-log-prefix", "--no-color", "worker", "cron")
    assert canary not in logs
    assert "private failure marker" not in logs
    assert "Traceback (most recent call last)" not in logs
    events = [json.loads(line) for line in logs.splitlines()]
    assert any(event.get("logger") == "rq.cron" for event in events)
    assert any(
        event.get("job_id") == job_id and event.get("pid") == 1 for event in events
    )
    failures = [
        event
        for event in events
        if event.get("job_id") == job_id and event["event"] == "rq_job_failed"
    ]
    assert len(failures) == 2
    assert len({event["pid"] for event in failures}) == 2
    for event in failures:
        assert event["pid"] > 1  # The worker is PID 1 in its container.
        assert event["queue"] == "reports"
        assert event["exception_type"] == "ValueError"
        assert event["stack"][-1]["function"] == "_execute"
        assert all(
            frame.keys() == {"file", "line", "function"} for frame in event["stack"]
        )
    first, second = (datetime.fromisoformat(event["timestamp"]) for event in failures)
    print(
        f"Reports job ran again {(second - first).total_seconds():.1f} s after its first failure. "
        "Both child failures logged a job ID, exception type and stack locations as JSON."
    )


def test_cron_sigterm_while_redis_is_down(stack: Stack) -> None:
    cron_id = stack.compose("ps", "-q", "cron")
    log_args = ("logs", "--no-log-prefix", "--no-color", "cron")
    unavailable = '"event": "cron_redis_unavailable"'
    previous = stack.compose(*log_args).count(unavailable)
    stack.compose("stop", "redis")
    try:
        deadline = monotonic() + 15
        while monotonic() < deadline:
            if stack.compose(*log_args).count(unavailable) > previous:
                break
            sleep(0.2)
        else:
            pytest.fail("Cron did not enter the Redis reconnect loop")
        stack.compose("stop", "-t", "5", "cron")
        assert (
            check_output(
                ["docker", "inspect", "-f", "{{.State.ExitCode}}", cron_id],
                text=True,
                timeout=10,
            ).strip()
            == "0"
        )
        assert '"event": "cron_shutdown"' in stack.compose(*log_args)
        print("Cron caught SIGTERM while waiting for Redis and exited with status 0.")
    finally:
        stack.compose("start", "--wait", "--wait-timeout", "25", "redis")
        stack.compose("start", "cron")
