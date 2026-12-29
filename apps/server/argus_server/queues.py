"""Queue names and worker liveness contract shared by the server processes."""

from collections.abc import Iterator
from datetime import UTC, datetime

from prometheus_client.core import GaugeMetricFamily
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue
from rq.job import Job
from rq.utils import utcparse

DEFAULT_QUEUE = "default"
WORKER_QUEUES = (
    "scans",
    "imports",
    "intel",
    "risk",
    "notify",
    "reports",
    DEFAULT_QUEUE,
)

WORKER_HEARTBEAT_KEY = "argus:worker:heartbeat"
WORKER_HEARTBEAT_INTERVAL = 10
WORKER_HEARTBEAT_TTL = 30


class QueueLag:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    def collect(self) -> Iterator[GaugeMetricFamily]:
        lag = GaugeMetricFamily(
            "argus_queue_wait_seconds",
            "Time spent waiting by the job at the front of each worker queue",
            labels=["queue"],
        )
        try:
            with self.redis.pipeline(transaction=False) as pipeline:
                for name in WORKER_QUEUES:
                    pipeline.lindex(Queue(name, connection=self.redis).key, 0)
                job_ids = pipeline.execute()
                for job_id in job_ids:
                    if job_id is not None:
                        pipeline.hget(Job.key_for(job_id.decode()), "enqueued_at")
                timestamps = iter(pipeline.execute())
        except RedisError:
            return

        now = datetime.now(UTC)
        for name, job_id in zip(WORKER_QUEUES, job_ids, strict=True):
            if job_id is None:
                lag.add_metric([name], 0)
                continue
            if (queued_at := next(timestamps)) is not None:
                age = now - utcparse(queued_at.decode())
                lag.add_metric([name], max(0, age.total_seconds()))
        yield lag
