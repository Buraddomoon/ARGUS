"""Request telemetry and baseline HTTP response headers."""

import logging
import re
from collections.abc import Mapping
from json import JSONDecoder
from os.path import basename
from time import perf_counter
from traceback import walk_tb
from types import TracebackType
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
REDACTED = "[redacted]"
CAMEL_CASE_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
SENSITIVE_KEY_PART = re.compile(
    r"(?<![a-z0-9])(?:authorization|cookie|password|passwd|token|secret|credentials?"
    r"|session|csrf|email|api[_-]?key|(?:database|redis)[_-]?url)(?![a-z0-9])",
    re.IGNORECASE,
)
# Start only at the edge of a candidate and never backtrack across its characters.
ASSIGNMENT_START = re.compile(
    r"""(?<![\w.-])(?P<quote>["'])?(?P<key>[\w.-]++)(?(quote)(?P=quote))\s*+[:=]\s*+"""
)
ASSIGNMENT_VALUE = re.compile(
    r'"(?:\\[\s\S]?|[^"\\])*+"?'
    r"|'(?:\\[\s\S]?|[^'\\])*+'?"
    rf"|{re.escape(REDACTED)}[^\s&,;}}\]]*+"
    r"|[^\s&,;}\]]++"
)
TEXT_HEADER_NAME = re.compile(r"(?:^|[._-])(?:authorization|cookie)$", re.IGNORECASE)
LINE_END = re.compile(r"[\r\n]")
JSON_DECODER = JSONDecoder(parse_int=str, parse_float=str)
CREDENTIAL_PATTERN = re.compile(
    r"\b(?:bearer|basic)[ \t]+[\w./+~=-]+"
    r"|(?<![\w+.-])[a-z][a-z0-9+.-]*+://[^\s/@<>\"']++@[^\s<>\"']++"
    r"|\b(?:gh[pousr]_|github_pat_|glpat-|xox[baprs]-|sk_(?:live|test)_)[a-z0-9_-]+"
    r"|(?<![\w.!#$%&'*+/=?^`{|}~-])[\w.!#$%&'*+/=?^`{|}~-]++@[\w-]++(?:\.[\w-]++)++",
    re.IGNORECASE,
)
logger = structlog.get_logger()


def sensitive_key(key: str) -> bool:
    return SENSITIVE_KEY_PART.search(CAMEL_CASE_BOUNDARY.sub("_", key)) is not None


def redact_assignments(text: str) -> str:
    parts: list[str] = []
    copied_until = 0
    for match in ASSIGNMENT_START.finditer(text):
        if match.start() < copied_until or not sensitive_key(match["key"]):
            continue

        start = match.end()
        quote = match["quote"]
        if quote is None and TEXT_HEADER_NAME.search(match["key"]):
            line_end = LINE_END.search(text, start)
            end = line_end.start() if line_end else len(text)
        elif text[start : start + 1] in ("{", "[") and not text.startswith(
            REDACTED, start
        ):
            try:
                _, end = JSON_DECODER.raw_decode(text, start)
            except ValueError, RecursionError:
                # The end of a malformed compound value is ambiguous.
                end = len(text)
        else:
            value = ASSIGNMENT_VALUE.match(text, start)
            if value is None:
                continue
            end = value.end()

        parts.append(text[copied_until : match.start()])
        parts.append(f"{match[0]}{quote}{REDACTED}{quote}" if quote else REDACTED)
        copied_until = end
    parts.append(text[copied_until:])
    return "".join(parts)


def redact(value: object) -> object:
    if isinstance(value, Mapping):
        return {
            key: REDACTED if sensitive_key(str(key)) else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    if isinstance(value, str):
        # Mask credentials first so a scheme or token prefix cannot be split by an assignment.
        return redact_assignments(CREDENTIAL_PATTERN.sub(REDACTED, value))
    return value


def redact_event(logger: WrappedLogger, method: str, event: EventDict) -> EventDict:
    return {
        key: REDACTED if sensitive_key(key) else redact(value)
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


def exception_details(
    exception_type: type[BaseException], traceback: TracebackType | None
) -> dict[str, object]:
    return {
        "exception_type": exception_type.__name__,
        "stack": [
            {
                "file": basename(frame.f_code.co_filename),
                "line": line,
                "function": frame.f_code.co_name,
            }
            for frame, line in walk_tb(traceback)
        ],
    }


class RQLogHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        if record.name == "rq.cron" and record.funcName == "enqueue":
            # The cron process emits this enqueue event with the RQ job ID.
            return
        fields: dict[str, object] = {"logger": record.name, "pid": record.process}
        if (
            record.name == "rq.worker"
            and record.funcName == "dequeue_job_and_maintain_ttl"
            and record.msg == "Worker %s: %s: %s"
            and isinstance(record.args, tuple)
        ):
            # RQ carries the ID in positional arguments before execution begins.
            _, fields["queue"], fields["job_id"] = record.args
        if record.exc_info is not None and record.exc_info[0] is not None:
            fields.update(exception_details(record.exc_info[0], record.exc_info[2]))
        for name in ("job_id", "queue"):
            if name in record.__dict__:
                fields[name] = record.__dict__[name]
        logger.log(record.levelno, record.getMessage(), **fields)


def configure_rq_logging() -> None:
    configure_logging()
    rq_logger = logging.getLogger("rq")
    rq_logger.handlers[:] = [RQLogHandler()]
    rq_logger.setLevel(logging.INFO)
    rq_logger.propagate = False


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
        # Catch application failures at the HTTP boundary to log metadata only.
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "unhandled_http_exception",
                **exception_details(type(exc), exc.__traceback__),
            )
            if response_started:
                # The server must terminate an incomplete response without logging the original exception.
                raise RuntimeError("HTTP response interrupted.") from None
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
