"""Run RQ's native cron scheduler and its queue heartbeat job."""

from datetime import UTC, datetime

from redis import Redis
from rq.cron import CronScheduler

from argus_server.queues import DEFAULT_QUEUE
from argus_server.settings import Settings

QUEUE_HEARTBEAT_JOB = "argus-queue-heartbeat"


def queue_heartbeat() -> str:
    """Record when a scheduled probe ran in the job's RQ result."""
    return datetime.now(UTC).isoformat()


def main() -> None:
    with Redis.from_url(
        str(Settings().redis_url), socket_connect_timeout=2, socket_timeout=2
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
        scheduler.start()  # type: ignore[no-untyped-call]  # RQ 3.1 has no annotation here.
