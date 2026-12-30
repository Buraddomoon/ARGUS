"""FastAPI application factory and version metadata."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version

from fastapi import FastAPI, Response
from fastapi.exceptions import RequestValidationError
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel
from redis import Redis
from redis.backoff import NoBackoff
from redis.retry import Retry
from starlette.exceptions import HTTPException

from argus_server.database.session import create_database_engine, create_session_factory
from argus_server.health import router as health_router
from argus_server.modules.outbox.metrics import OutboxMetrics
from argus_server.observability import (
    RequestMetrics,
    RequestMiddleware,
    configure_logging,
)
from argus_server.pagination import CursorCodec
from argus_server.problems import (
    PROBLEM_MEDIA_TYPE,
    ConventionError,
    ProblemDetails,
    convention_problem,
    http_problem,
    invalid_request_problem,
)
from argus_server.queues import QueueLag
from argus_server.settings import Settings

API_VERSION = "v1"
SERVER_VERSION = version("argus-server")
SUPPORTED_BUNDLE_FORMATS = (1,)


class Metadata(BaseModel):
    api_version: str
    server_version: str
    supported_bundle_formats: tuple[int, ...]


def create_app(settings: Settings | None = None) -> FastAPI:
    config = Settings() if settings is None else settings
    configure_logging()
    metrics = RequestMetrics()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        database = create_database_engine(config.postgres_url(), connect_timeout=2)
        try:
            with Redis.from_url(
                str(config.redis_url),
                socket_connect_timeout=2,
                socket_timeout=2,
                retry=Retry(NoBackoff(), 0),
            ) as redis:
                app.state.database = database
                app.state.sessions = create_session_factory(database)
                app.state.redis = redis
                queue_lag = QueueLag(redis)
                outbox = OutboxMetrics(database)
                metrics.registry.register(queue_lag)
                metrics.registry.register(outbox)
                try:
                    yield
                finally:
                    metrics.registry.unregister(outbox)
                    metrics.registry.unregister(queue_lag)
        finally:
            database.dispose()

    app = FastAPI(
        title="ARGUS",
        version=API_VERSION,
        openapi_url=f"/api/{API_VERSION}/openapi.json",
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )
    cursor_key = config.cursor_signing_key
    app.state.cursor_codec = (
        CursorCodec(bytes.fromhex(cursor_key.get_secret_value()))
        if cursor_key is not None
        else None
    )
    app.add_middleware(
        RequestMiddleware,
        metrics=metrics,
        web_origin=str(config.web_origin).rstrip("/") if config.web_origin else None,
    )
    app.add_exception_handler(HTTPException, http_problem)
    app.add_exception_handler(RequestValidationError, invalid_request_problem)
    app.add_exception_handler(ConventionError, convention_problem)
    app.include_router(health_router)

    @app.get(
        f"/api/{API_VERSION}/meta",
        tags=["meta"],
        responses={
            500: {
                "description": "Unexpected server error",
                "content": {
                    PROBLEM_MEDIA_TYPE: {"schema": ProblemDetails.model_json_schema()}
                },
            }
        },
    )
    def meta() -> Metadata:
        return Metadata(
            api_version=API_VERSION,
            server_version=SERVER_VERSION,
            supported_bundle_formats=SUPPORTED_BUNDLE_FORMATS,
        )

    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics() -> Response:
        return Response(
            generate_latest(metrics.registry), media_type=CONTENT_TYPE_LATEST
        )

    return app
