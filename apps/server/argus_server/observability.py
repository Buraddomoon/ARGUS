"""Request telemetry and baseline HTTP response headers."""

import logging
import re
from collections.abc import Mapping
from time import perf_counter
from uuid import uuid4

import structlog
from prometheus_client import CollectorRegistry, Counter, Histogram
from starlette.datastructures import MutableHeaders
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from structlog.types import EventDict, WrappedLogger

from argus_server.problems import problem_response

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}
METHODS = {
    "GET",
    "HEAD",
    "POST",
    "PUT",
    "PATCH",
    "DELETE",
    "OPTIONS",
    "TRACE",
    "CONNECT",
}
SENSITIVE_KEYS = {
    "authorization",
    "proxy_authorization",
    "cookie",
    "set_cookie",
    "password",
    "postgres_password",
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "secret",
    "database_url",
    "redis_url",
}
CREDENTIAL_PATTERN = re.compile(
    r"(?i)\b(?:bearer|basic)\s+[\w./+~=-]+"
    r"|\b(?:authorization|proxy-authorization|cookie|set-cookie)\s*[:=][^\r\n]*"
)
logger = structlog.get_logger()


def redact(value: object) -> object:
    if isinstance(value, Mapping):
        return {
            key: "[redacted]"
            if str(key).lower().replace("-", "_") in SENSITIVE_KEYS
            else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return CREDENTIAL_PATTERN.sub("[redacted]", value)
    return value


def redact_event(logger: WrappedLogger, method: str, event: EventDict) -> EventDict:
    return {
        key: "[redacted]"
        if key.lower().replace("-", "_") in SENSITIVE_KEYS
        else redact(value)
        for key, value in event.items()
    }


def configure_logging() -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_event,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(),
    )


class RequestMetrics:
    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "argus_http_requests_total",
            "HTTP requests",
            ("method", "route", "status"),
            registry=self.registry,
        )
        self.duration = Histogram(
            "argus_http_request_duration_seconds",
            "HTTP request duration in seconds",
            ("method", "route"),
            registry=self.registry,
        )


class RequestMiddleware:
    def __init__(
        self, app: ASGIApp, metrics: RequestMetrics, web_origin: str | None
    ) -> None:
        self.app = app
        self.metrics = metrics
        self.handle: ASGIApp = self.handle_http
        if web_origin is not None:
            self.handle = CORSMiddleware(
                self.handle,
                allow_origins=[web_origin],
                allow_credentials=True,
                allow_headers=["Authorization"],
                expose_headers=["X-Request-ID"],
            )

    async def handle_http(self, scope: Scope, receive: Receive, send: Send) -> None:
        response_started = False

        async def track_start(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, track_start)
        except Exception:
            if response_started:
                raise
            response = problem_response(Request(scope), 500)
            await response(scope, receive, send)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())
        scope.setdefault("state", {})["request_id"] = request_id
        context = structlog.contextvars.bind_contextvars(request_id=request_id)
        started = perf_counter()
        status = 500

        async def send_with_headers(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    headers[name] = value
                headers["X-Request-ID"] = request_id
                if scope.get("scheme") == "https":
                    headers["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        try:
            await self.handle(scope, receive, send_with_headers)
        finally:
            duration = perf_counter() - started
            method = scope["method"] if scope["method"] in METHODS else "OTHER"
            route = getattr(scope.get("route"), "path", None) or "unmatched"
            if route != "/metrics":
                self.metrics.requests.labels(method, route, status).inc()
                self.metrics.duration.labels(method, route).observe(duration)
            logger.log(
                logging.ERROR if status >= 500 else logging.INFO,
                "http_request",
                method=method,
                route=route,
                status=status,
                duration_ms=round(duration * 1000, 3),
            )
            structlog.contextvars.reset_contextvars(**context)
