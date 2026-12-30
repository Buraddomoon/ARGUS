"""Reusable idempotent creation with a Redis replay cache and durable receipts."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps
from typing import Annotated
from uuid import UUID

from fastapi import Header, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from psycopg.errors import LockNotAvailable
from pydantic import AwareDatetime, BaseModel, JsonValue, ValidationError
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from starlette.responses import JSONResponse, Response

from argus_server.database.idempotency import IdempotencyReceipt
from argus_server.problems import ConventionError, ConventionProblem

REPLAY_WINDOW = timedelta(hours=24)
LOCK_TIMEOUT = "2s"


@dataclass(frozen=True)
class CreatedResource:
    id: UUID
    body: JsonValue
    location: str
    status_code: int = 201


class CachedResponse(BaseModel):
    body_digest: str
    status_code: int
    location: str
    body: str
    replay_until: AwareDatetime

    def replay(self, body_digest: bytes) -> Response:
        verify_body(self.body_digest == body_digest.hex())
        return Response(
            self.body,
            status_code=self.status_code,
            media_type="application/json",
            headers={"Location": self.location},
        )


def verify_body(matches: bool) -> None:
    if not matches:
        raise ConventionError(ConventionProblem.KEY_MISMATCH)


def lock_receipt(session: Session, scope_digest: bytes) -> None:
    lock_id = int.from_bytes(scope_digest[:8], signed=True)
    previous_timeout = session.scalar(select(func.current_setting("lock_timeout")))
    session.execute(select(func.set_config("lock_timeout", LOCK_TIMEOUT, True)))
    try:
        session.execute(select(func.pg_advisory_xact_lock(lock_id)))
    except OperationalError as exc:
        if isinstance(exc.orig, LockNotAvailable):
            raise ConventionError(ConventionProblem.IN_PROGRESS) from None
        raise
    session.execute(select(func.set_config("lock_timeout", previous_timeout, True)))


@dataclass(frozen=True)
class IdempotentRequest:
    sessions: sessionmaker[Session]
    redis: Redis
    route: bytes
    key: str
    body_digest: bytes

    def execute(
        self,
        principal: UUID,
        *,
        create: Callable[[Session], CreatedResource],
        current: Callable[[Session, UUID], JsonValue],
    ) -> Response:
        """Run after authorization, with the authenticated principal's stable ID.

        Use the supplied session for both callbacks and leave commit to this
        method. The creation can enqueue durable effects in the same transaction.
        """
        scope = sha256(principal.bytes + self.route + self.key.encode("ascii")).digest()
        cache_key = f"argus:idempotency:v1:{scope.hex()}"
        cached = self.read_cache(cache_key)
        if cached is not None:
            return cached.replay(self.body_digest)

        with self.sessions.begin() as session:
            lock_receipt(session, scope)
            receipt = session.get(IdempotencyReceipt, scope)
            if receipt is None:
                created = create(session)
                created_response = JSONResponse(
                    created.body,
                    status_code=created.status_code,
                    headers={"Location": created.location},
                )
                receipt = IdempotencyReceipt(
                    scope_digest=scope,
                    body_digest=self.body_digest,
                    resource_id=created.id,
                    status_code=created.status_code,
                    location=created.location,
                    original_body=bytes(created_response.body).decode("utf-8"),
                    replay_until=datetime.now(UTC) + REPLAY_WINDOW,
                )
                session.add(receipt)
            verify_body(receipt.body_digest == self.body_digest)
            if receipt.replay_until <= datetime.now(UTC):
                receipt.original_body = None
                return JSONResponse(
                    current(session, receipt.resource_id),
                    status_code=receipt.status_code,
                    headers={"Location": receipt.location},
                )
            assert receipt.original_body is not None
            cached = CachedResponse(
                body_digest=receipt.body_digest.hex(),
                status_code=receipt.status_code,
                location=receipt.location,
                body=receipt.original_body,
                replay_until=receipt.replay_until,
            )

        response = cached.replay(self.body_digest)
        try:
            self.redis.set(
                cache_key, cached.model_dump_json(), pxat=cached.replay_until
            )
        except RedisError:
            # The transaction committed without depending on Redis availability.
            pass
        return response

    def read_cache(self, key: str) -> CachedResponse | None:
        try:
            payload = self.redis.get(key)
            if payload is not None:
                cached = CachedResponse.model_validate_json(payload)
                if cached.replay_until > datetime.now(UTC):
                    return cached
        except RedisError, ValidationError:
            pass
        return None


async def idempotency_key(
    request: Request,
    key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^[!-~]{1,255}$")],
) -> IdempotentRequest:
    if len(request.headers.getlist("Idempotency-Key")) != 1:
        raise RequestValidationError(
            [{"loc": ("header", "Idempotency-Key"), "type": "multiple_values"}]
        )
    route = dumps(
        (
            request.method,
            request.scope["route"].path,
            jsonable_encoder(request.path_params),
        ),
        sort_keys=True,
    ).encode("utf-8")
    return IdempotentRequest(
        request.app.state.sessions,
        request.app.state.redis,
        route,
        key,
        sha256(await request.body()).digest(),
    )
