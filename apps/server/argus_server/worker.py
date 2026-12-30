"""Run the RQ consumer for the server queues."""

from types import TracebackType

import structlog
from redis import Redis
from redis.client import Pipeline
from redis.exceptions import ConnectionError, TimeoutError
from rq import Queue, Worker
from rq.job import Job
from rq.job_lifecycle import call_exception_handlers

from argus_server.observability import configure_rq_logging
from argus_server.queues import (
    WORKER_HEARTBEAT_INTERVAL,
    WORKER_HEARTBEAT_KEY,
    WORKER_HEARTBEAT_TTL,
    WORKER_QUEUES,
)
from argus_server.settings import Settings


class ArgusWorker(Worker):
    @property
    def dequeue_timeout(self) -> int:
        # Let the parent refresh its heartbeat even when all queues are empty.
        return WORKER_HEARTBEAT_INTERVAL

    def heartbeat(
        self, timeout: int | None = None, pipeline: Pipeline | None = None
    ) -> None:
        super().heartbeat(timeout, pipeline)
        # Only the worker parent can report that it is still consuming jobs.
        if not self.is_horse and self.last_heartbeat is not None:
            connection = self.connection if pipeline is None else pipeline
            connection.set(
                WORKER_HEARTBEAT_KEY,
                self.last_heartbeat.isoformat(),
                ex=WORKER_HEARTBEAT_TTL,
            )

    def execute_job(self, job: Job, queue: Queue) -> None:
        # The forked work horse inherits the job context for its own logs.
        with structlog.contextvars.bound_contextvars(job_id=job.id, queue=queue.name):
            super().execute_job(job, queue)

    def handle_exception(
        self,
        job: Job,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        # RQ's default handler embeds the exception and arguments in a text log.
        self.log.error(
            "rq_job_failed",
            extra={"job_id": job.id, "queue": job.origin},
            exc_info=(
                (exception_type, exception, traceback)
                if exception_type is not None and exception is not None
                else None
            ),
        )
        call_exception_handlers(
            self._exc_handlers, job, exception_type, exception, traceback
        )


def main() -> None:
    configure_rq_logging()
    try:
        with Redis.from_url(
            str(Settings().redis_url), socket_connect_timeout=2
        ) as redis:
            worker = ArgusWorker(
                WORKER_QUEUES,
                connection=redis,
                job_monitoring_interval=WORKER_HEARTBEAT_INTERVAL,
                log_job_description=False,
            )
            worker.work()
    except (ConnectionError, TimeoutError) as exc:
        structlog.get_logger().warning(
            "worker_redis_unavailable", exception_type=type(exc).__name__
        )
        raise SystemExit(1) from None
