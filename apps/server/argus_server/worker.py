"""Run the RQ consumer for the server queues."""

from redis import Redis
from redis.client import Pipeline
from rq import Worker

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


def main() -> None:
    with Redis.from_url(str(Settings().redis_url), socket_connect_timeout=2) as redis:
        worker = ArgusWorker(
            WORKER_QUEUES,
            connection=redis,
            job_monitoring_interval=WORKER_HEARTBEAT_INTERVAL,
            log_job_description=False,
        )
        worker.work()
