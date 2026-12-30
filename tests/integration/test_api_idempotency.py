"""Exercise the idempotency dependency with real PostgreSQL and Redis."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email import policy
from email.parser import BytesParser
from hashlib import sha256
from json import dumps
from os import environ
from subprocess import Popen
from sys import executable
from threading import Event
from time import monotonic, sleep
from typing import Annotated
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from argus_server.app import create_app
from argus_server.database.idempotency import (
    SNAPSHOT_CLEANUP_JOB,
    IdempotencyReceipt,
)
from argus_server.idempotency import (
    CreatedResource,
    IdempotentRequest,
    idempotency_key,
    raw_body_digest,
)
from argus_server.queues import DEFAULT_QUEUE
from fastapi import Depends, Header, HTTPException, Request, Response
from fastapi.testclient import TestClient
from httpx2 import Response as ClientResponse
from pydantic import BaseModel, JsonValue
from redis import Redis
from rq import Queue, SimpleWorker
from rq.cron import get_cron_job_ids
from sqlalchemy import Engine, String, func, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

pytestmark = pytest.mark.integration

KEY_MISMATCH = "urn:uuid:11f1c722-d288-4c72-9c4a-f9afde3ed880"
IN_PROGRESS = "urn:uuid:17d8b3cb-70c1-44c6-85b8-ea1adbc157c0"


class Base(DeclarativeBase): ...


class Resource(Base):
    __tablename__ = "probe_resource"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    value: Mapped[str] = mapped_column(String(32))


class Payload(BaseModel):
    value: str


async def upload_inputs(request: Request) -> tuple[str, bytes]:
    # A bounded multipart probe. The creation digest includes the file and field,
    # while the test parser only buffers up to its deliberately small request cap.
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 1024:
            raise HTTPException(413)
        raw.extend(chunk)
    content_type = request.headers["content-type"].encode("ascii")
    parts = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + content_type + b"\r\n\r\n" + raw
    )
    fields = {
        part.get_param("name", header="content-disposition"): part.get_payload(
            decode=True
        )
        for part in parts.iter_parts()
    }
    file = fields["file"]
    label = fields["label"]
    assert isinstance(file, bytes) and isinstance(label, bytes)
    name = label.decode("utf-8")
    digest = sha256(
        dumps(
            {"file": sha256(file).hexdigest(), "label": name}, sort_keys=True
        ).encode()
    ).digest()
    return name, digest


@dataclass
class Probe:
    client: TestClient
    redis: Redis
    engine: Engine
    started: Event
    release: Event
    fail: Event

    def count(self) -> int | None:
        with Session(self.engine) as session:
            return session.scalar(select(func.count()).select_from(Resource))


@pytest.fixture
def probe(
    database_engine: Engine, migration_config: Config, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Probe]:
    redis_url = environ.get("ARGUS_TEST_REDIS_URL")
    if not redis_url:
        pytest.skip("Set ARGUS_TEST_REDIS_URL to disposable Compose Redis.")
    with Redis.from_url(redis_url) as redis, database_engine.connect() as connection:
        assert redis.dbsize() == 0, (
            "Use a dedicated empty Redis database for this suite."
        )
        migration_config.attributes["connection"] = connection
        command.upgrade(migration_config, "head")
        command.check(migration_config)
        Base.metadata.create_all(database_engine)
        monkeypatch.setenv("ARGUS_REDIS_URL", redis_url)
        monkeypatch.setenv(
            "ARGUS_DATABASE_URL",
            database_engine.url.render_as_string(hide_password=False),
        )
        started, release, fail = Event(), Event(), Event()
        release.set()
        app = create_app()

        def create_resource(
            collection: str,
            value: str,
            actor: UUID,
            operation: IdempotentRequest,
            digest: bytes,
        ) -> Response:
            def create(session: Session) -> CreatedResource:
                resource = Resource(id=uuid4(), value=value)
                session.add(resource)
                session.flush()
                started.set()
                if not release.wait(10):
                    raise AssertionError(
                        "Test did not release the creation transaction."
                    )
                if fail.is_set():
                    raise HTTPException(503)
                return CreatedResource(
                    resource.id,
                    {"id": str(resource.id), "value": resource.value},
                    f"/api/v1/probe/{collection}/{resource.id}",
                    202,
                )

            def current(session: Session, resource_id: UUID) -> JsonValue:
                resource = session.get(Resource, resource_id)
                if resource is None:
                    raise HTTPException(404)
                return {"id": str(resource.id), "value": resource.value}

            return operation.execute(
                actor, body_digest=digest, create=create, current=current
            )

        @app.post("/api/v1/probe/{collection}")
        def json_create(
            collection: str,
            payload: Payload,
            actor: Annotated[UUID, Header()],
            operation: Annotated[IdempotentRequest, Depends(idempotency_key)],
            digest: Annotated[bytes, Depends(raw_body_digest)],
        ) -> Response:
            return create_resource(collection, payload.value, actor, operation, digest)

        @app.post("/api/v1/upload-probe")
        def upload(
            actor: Annotated[UUID, Header()],
            operation: Annotated[IdempotentRequest, Depends(idempotency_key)],
            inputs: Annotated[tuple[str, bytes], Depends(upload_inputs)],
        ) -> Response:
            value, digest = inputs
            return create_resource("uploads", value, actor, operation, digest)

        try:
            with TestClient(app) as client:
                yield Probe(client, redis, database_engine, started, release, fail)
        finally:
            if keys := list(redis.scan_iter(match="argus:idempotency:v1:*")):
                redis.delete(*keys)


def headers() -> dict[str, str]:
    return {"Actor": str(uuid4()), "Idempotency-Key": "synthetic-request-key"}


def test_replays_exact_response_with_or_without_redis_then_returns_current_state(
    probe: Probe,
) -> None:
    path = "/api/v1/probe/alpha"
    request_headers = headers()
    body = {"value": "initial"}
    original = probe.client.post(path, headers=request_headers, json=body)
    assert original.status_code == 202
    resource_id = UUID(original.json()["id"])
    assert original.headers["location"] == f"{path}/{resource_id}"
    (cache_key,) = probe.redis.keys("argus:idempotency:v1:*")
    assert 86_390 < probe.redis.ttl(cache_key) <= 86_400
    assert request_headers["Idempotency-Key"].encode() not in cache_key

    with Session(probe.engine) as session, session.begin():
        session.execute(
            update(Resource).where(Resource.id == resource_id).values(value="updated")
        )

    for flush in (False, True):
        if flush:
            probe.redis.flushdb()
        repeat = probe.client.post(path, headers=request_headers, json=body)
        assert (repeat.status_code, repeat.content, repeat.headers["location"]) == (
            original.status_code,
            original.content,
            original.headers["location"],
        )
        assert probe.count() == 1

    with Session(probe.engine) as session, session.begin():
        session.execute(
            update(IdempotencyReceipt).values(
                replay_until=datetime.now(UTC) - timedelta(seconds=1)
            )
        )
    probe.redis.delete(cache_key)
    expired = probe.client.post(path, headers=request_headers, json=body)
    assert expired.status_code == 202
    assert expired.headers["location"] == original.headers["location"]
    assert expired.json() == {"id": str(resource_id), "value": "updated"}
    assert probe.count() == 1
    assert probe.redis.dbsize() == 0
    mismatch = probe.client.post(
        path, headers=request_headers, json={"value": "different"}
    )
    assert mismatch.status_code == 422
    assert mismatch.json()["type"] == KEY_MISMATCH
    assert probe.count() == 1

    with Session(probe.engine) as session, session.begin():
        resource = session.get_one(Resource, resource_id)
        session.delete(resource)
    assert (
        probe.client.post(path, headers=request_headers, json=body).status_code == 404
    )
    assert probe.count() == 0


def test_mismatched_key_creates_nothing_and_is_scoped_to_actor_and_route(
    probe: Probe,
) -> None:
    path = "/api/v1/probe/alpha"
    request_headers = headers()
    assert (
        probe.client.post(
            path, headers=request_headers, json={"value": "first"}
        ).status_code
        == 202
    )
    for flush in (False, True):
        if flush:
            probe.redis.flushdb()
        mismatch = probe.client.post(
            path, headers=request_headers, json={"value": "private-value"}
        )
        assert mismatch.status_code == 422
        assert mismatch.headers["content-type"] == "application/problem+json"
        assert mismatch.json()["type"] == KEY_MISMATCH
        assert "private-value" not in mismatch.text
        assert probe.count() == 1

    assert (
        probe.client.post(
            path, headers=headers(), json={"value": "second actor"}
        ).status_code
        == 202
    )
    assert (
        probe.client.post(
            "/api/v1/probe/beta",
            headers=request_headers,
            json={"value": "second route"},
        ).status_code
        == 202
    )
    assert probe.count() == 3


def test_expired_replay_commits_snapshot_cleanup_even_for_deleted_resource(
    probe: Probe,
) -> None:
    path = "/api/v1/probe/alpha"
    request_headers, body = headers(), {"value": "deleted"}
    original = probe.client.post(path, headers=request_headers, json=body)
    assert original.status_code == 202
    resource_id = UUID(original.json()["id"])
    with Session(probe.engine) as session, session.begin():
        session.delete(session.get_one(Resource, resource_id))
        receipt = session.scalars(select(IdempotencyReceipt)).one()
        assert receipt.original_body is not None
        receipt.replay_until = datetime.now(UTC) - timedelta(seconds=1)
    probe.redis.flushdb()

    assert (
        probe.client.post(path, headers=request_headers, json=body).status_code == 404
    )
    with Session(probe.engine) as session:
        receipt = session.scalars(select(IdempotencyReceipt)).one()
        assert receipt.resource_id == resource_id
        assert receipt.original_body is None
    assert probe.count() == 0


def test_cron_and_worker_purge_expired_snapshots_without_replay(probe: Probe) -> None:
    path = "/api/v1/probe/alpha"
    expired = probe.client.post(path, headers=headers(), json={"value": "expired"})
    active = probe.client.post(path, headers=headers(), json={"value": "active"})
    assert expired.status_code == active.status_code == 202
    expired_id = UUID(expired.json()["id"])
    active_id = UUID(active.json()["id"])
    with Session(probe.engine) as session, session.begin():
        session.execute(
            update(IdempotencyReceipt)
            .where(IdempotencyReceipt.resource_id == expired_id)
            .values(replay_until=datetime.now(UTC) - timedelta(seconds=1))
        )

    queue = Queue(DEFAULT_QUEUE, connection=probe.redis)
    try:
        with Popen(
            [executable, "-c", "from argus_server.cron import main; main()"]
        ) as cron:
            try:
                deadline = monotonic() + 10
                while not get_cron_job_ids(SNAPSHOT_CLEANUP_JOB, probe.redis):
                    assert cron.poll() is None, (
                        "Cron exited before scheduling snapshot cleanup."
                    )
                    assert monotonic() < deadline, (
                        "Cron did not schedule snapshot cleanup."
                    )
                    sleep(0.05)
            finally:
                cron.terminate()
                cron.wait(timeout=5)
        assert SimpleWorker([queue], connection=probe.redis).work(burst=True)
    finally:
        probe.redis.flushdb()

    with Session(probe.engine) as session:
        receipts = {
            receipt.resource_id: receipt
            for receipt in session.scalars(select(IdempotencyReceipt))
        }
        assert receipts[expired_id].original_body is None
        assert receipts[expired_id].location == expired.headers["location"]
        assert receipts[active_id].original_body == active.text
    assert probe.count() == 2


def test_multipart_replay_fingerprints_inputs_without_reading_the_raw_body(
    probe: Probe,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail_if_buffered(request: Request) -> bytes:
        raise AssertionError(
            "The upload probe must consume the request through its stream."
        )

    monkeypatch.setattr(Request, "body", fail_if_buffered)
    request_headers = headers()

    def upload(boundary: str, file: str, label: str = "report") -> ClientResponse:
        return probe.client.post(
            "/api/v1/upload-probe",
            headers={
                **request_headers,
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            },
            content=(
                f'--{boundary}\r\nContent-Disposition: form-data; name="label"\r\n\r\n{label}\r\n'
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="report.json"\r\n\r\n{file}\r\n'
                f"--{boundary}--\r\n"
            ).encode(),
        )

    first = upload("first-boundary", "opaque file content")
    replay = upload("different-boundary", "opaque file content")
    assert first.status_code == replay.status_code == 202
    assert first.content == replay.content
    assert first.headers["location"] == replay.headers["location"]
    assert (
        upload(
            "third-boundary", "opaque file content", label="another label"
        ).status_code
        == 422
    )
    assert upload("fourth-boundary", "different file content").status_code == 422
    assert upload("oversized-boundary", "A" * 1024).status_code == 413
    assert probe.count() == 1


def test_concurrent_idempotent_requests_wait_even_after_redis_flush(
    probe: Probe,
) -> None:
    request_headers = headers()
    path = "/api/v1/probe/alpha"
    probe.release.clear()
    with ThreadPoolExecutor(max_workers=2) as pool:
        primary = pool.submit(
            probe.client.post, path, headers=request_headers, json={"value": "one"}
        )
        try:
            assert probe.started.wait(5)
            probe.redis.flushdb()
            repeat = pool.submit(
                probe.client.post, path, headers=request_headers, json={"value": "one"}
            )
            deadline = monotonic() + 1.5
            with probe.engine.connect() as connection:
                while not connection.scalar(
                    text(
                        "SELECT EXISTS (SELECT 1 FROM pg_locks WHERE locktype = 'advisory' "
                        "AND NOT granted AND database = (SELECT oid FROM pg_database WHERE datname = current_database()))"
                    )
                ):
                    assert monotonic() < deadline, (
                        "Repeat did not wait on the receipt lock."
                    )
                    sleep(0.01)
        finally:
            probe.release.set()
        first_response, repeated_response = primary.result(5), repeat.result(5)
    assert first_response.status_code == repeated_response.status_code == 202
    assert first_response.content == repeated_response.content
    assert first_response.headers["location"] == repeated_response.headers["location"]
    assert probe.count() == 1


def test_concurrent_repeat_times_out_and_can_retry(probe: Probe) -> None:
    request_headers = headers()
    path = "/api/v1/probe/alpha"
    payload = {"value": "one"}
    probe.release.clear()
    with ThreadPoolExecutor(max_workers=1) as pool:
        primary = pool.submit(
            probe.client.post, path, headers=request_headers, json=payload
        )
        try:
            assert probe.started.wait(5)
            timeout = probe.client.post(path, headers=request_headers, json=payload)
            assert timeout.status_code == 409
            assert timeout.json()["type"] == IN_PROGRESS
        finally:
            probe.release.set()
        first = primary.result(5)
    retried = probe.client.post(path, headers=request_headers, json=payload)
    assert first.status_code == retried.status_code == 202
    assert first.content == retried.content
    assert probe.count() == 1


def test_failed_create_rolls_back_and_does_not_reserve_the_key(probe: Probe) -> None:
    path = "/api/v1/probe/alpha"
    request_headers = headers()
    probe.fail.set()
    rejected = probe.client.post(path, headers=request_headers, json={"value": "fail"})
    assert rejected.status_code == 503
    assert probe.count() == 0
    assert probe.redis.dbsize() == 0
    probe.fail.clear()
    retry = probe.client.post(path, headers=request_headers, json={"value": "succeed"})
    assert retry.status_code == 202
    assert probe.count() == 1


def test_receipt_downgrade_rejects_existing_receipts(
    probe: Probe, migration_config: Config
) -> None:
    previous = "0003_outbox_metrics_indexes"
    command.downgrade(migration_config, previous)
    command.upgrade(migration_config, "head")
    path = "/api/v1/probe/alpha"
    request_headers = headers()
    assert (
        probe.client.post(
            path, headers=request_headers, json={"value": "one"}
        ).status_code
        == 202
    )
    with pytest.raises(DBAPIError, match="Cannot discard receipts"):
        command.downgrade(migration_config, previous)
    probe.redis.flushdb()
    assert (
        probe.client.post(
            path, headers=request_headers, json={"value": "one"}
        ).status_code
        == 202
    )
    assert probe.count() == 1
