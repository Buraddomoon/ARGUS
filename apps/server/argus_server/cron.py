"""Run RQ's native cron scheduler and its queue heartbeat job."""

from contextlib import suppress
from datetime import UTC, datetime
from signal import SIGINT, SIGTERM, signal
from time import sleep
from types import FrameType

import structlog
from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import ConnectionError, TimeoutError
from redis.retry import Retry
from rq.cron import CronScheduler
from rq.exceptions import SchedulerNotFound, StopRequested
from rq.scheduler import RQScheduler

from argus_server.database.idempotency import (
    SNAPSHOT_CLEANUP_JOB,
    purge_expired_idempotency_snapshots,
)
from argus_server.modules.outbox.jobs import OUTBOX_DISPATCH_JOB, dispatch_outbox
from argus_server.observability import configure_rq_logging
from argus_server.queues import DEFAULT_QUEUE, WORKER_QUEUES
from argus_server.settings import Settings

QUEUE_HEARTBEAT_JOB = "argus-queue-heartbeat"
logger = structlog.get_logger()


def queue_heartbeat() -> str:
    """Record when a scheduled probe ran in the job's RQ result."""
    return datetime.now(UTC).isoformat()


def request_stop(signum: int, frame: FrameType | None) -> None:
    raise StopRequested


def run_schedulers(cron: CronScheduler, delayed: RQScheduler) -> None:
    connected: bool | None = None
    try:
        while True:
            try:
                if not connected:
                    cron.connection.ping()
                    cron.register_birth()
                    delayed.register_birth()
                if not connected or delayed.should_reacquire_locks:
                    delayed.acquire_locks()  # type: ignore[no-untyped-call]

                if enqueued := cron.enqueue_jobs():
                    cron.save()
                    for schedule in enqueued:
                        for job_id in schedule.get_job_ids(cron.connection, end=0):
                            logger.info(
                                "cron_job_enqueued",
                                job_id=job_id,
                                queue=schedule.queue_name,
                            )
                cron.heartbeat()
                delayed.heartbeat()  # type: ignore[no-untyped-call]
                delayed.enqueue_scheduled_jobs()  # type: ignore[no-untyped-call]
            except (ConnectionError, TimeoutError) as exc:
                if connected is not False:
                    logger.warning(
                        "cron_redis_unavailable", exception_type=type(exc).__name__
                    )
                connected = False
            else:
                if connected is False:
                    logger.info("cron_redis_reconnected")
                connected = True
            sleep(1)
    except StopRequested:
        logger.info("cron_shutdown")
    finally:
        if connected:
            # If Redis is down, its scheduler records and locks expire on their own.
            with suppress(ConnectionError, TimeoutError):
                with suppress(SchedulerNotFound):
                    cron.register_death()
                delayed.stop()  # type: ignore[no-untyped-call]


def main() -> None:
    configure_rq_logging()
    signal(SIGINT, request_stop)
    signal(SIGTERM, request_stop)
    with Redis.from_url(
        str(Settings().redis_url),
        socket_connect_timeout=2,
        socket_timeout=2,
        retry=Retry(NoBackoff(), 0),
    ) as redis:
        scheduler = CronScheduler(connection=redis)
        scheduler.register(
            queue_heartbeat,
            DEFAULT_QUEUE,
            interval=60,
            job_timeout=5,
            ttl=45,
            result_ttl=300,
            failure_ttl=300,
            name=QUEUE_HEARTBEAT_JOB,
        )
        scheduler.register(
            dispatch_outbox,
            DEFAULT_QUEUE,
            interval=5,
            job_timeout=30,
            ttl=30,
            result_ttl=0,
            failure_ttl=300,
            name=OUTBOX_DISPATCH_JOB,
        )
        scheduler.register(
            purge_expired_idempotency_snapshots,
            DEFAULT_QUEUE,
            interval=60,
            job_timeout=30,
            ttl=60,
            result_ttl=0,
            failure_ttl=300,
            name=SNAPSHOT_CLEANUP_JOB,
        )
        # RQ has separate schedulers for recurring jobs and delayed retries.
        # Drive both in one process so a Redis reconnect restores both.
        run_schedulers(scheduler, RQScheduler(WORKER_QUEUES, connection=redis))
