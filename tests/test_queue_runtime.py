"""Check worker and cron behavior without a Redis service."""

from datetime import UTC, datetime, timedelta
from signal import SIGINT, SIGTERM
from unittest.mock import MagicMock, call, create_autospec

import pytest
from argus_server import cron, worker
from argus_server.database.idempotency import (
    SNAPSHOT_CLEANUP_JOB,
    purge_expired_idempotency_snapshots,
)
from argus_server.modules.outbox.jobs import OUTBOX_DISPATCH_JOB, dispatch_outbox
from argus_server.queues import (
    DEFAULT_QUEUE,
    WORKER_HEARTBEAT_KEY,
    WORKER_HEARTBEAT_TTL,
    WORKER_QUEUES,
    QueueLag,
)
from redis import Redis
from redis.exceptions import ConnectionError
from rq import Queue, Worker
from rq.cron import CronScheduler
from rq.exceptions import StopRequested
from rq.scheduler import RQScheduler


def test_cron_restores_both_schedulers_after_redis_reconnects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recurring = create_autospec(CronScheduler, instance=True)
    recurring.connection = create_autospec(Redis, instance=True)
    recurring.connection.ping.side_effect = [ConnectionError(), True]
    delayed = create_autospec(RQScheduler, instance=True)
    schedule = MagicMock(queue_name=DEFAULT_QUEUE)
    schedule.get_job_ids.return_value = ["scheduled-job"]
    recurring.enqueue_jobs.return_value = [schedule]
    logger = MagicMock()
    monkeypatch.setattr(cron, "logger", logger)
    monkeypatch.setattr(cron, "sleep", MagicMock(side_effect=[None, StopRequested()]))

    cron.run_schedulers(recurring, delayed)

    assert recurring.connection.ping.call_count == 2
    recurring.register_birth.assert_called_once_with()
    recurring.save.assert_called_once_with()
    recurring.heartbeat.assert_called_once_with()
    recurring.register_death.assert_called_once_with()
    delayed.register_birth.assert_called_once_with()
    delayed.acquire_locks.assert_called_once_with()
    delayed.enqueue_scheduled_jobs.assert_called_once_with()
    delayed.stop.assert_called_once_with()
    logger.warning.assert_called_once_with(
        "cron_redis_unavailable", exception_type="ConnectionError"
    )
    assert logger.info.call_args_list == [
        call("cron_job_enqueued", job_id="scheduled-job", queue=DEFAULT_QUEUE),
        call("cron_redis_reconnected"),
        call("cron_shutdown"),
    ]


def test_cron_registers_the_periodic_jobs_and_shutdown_signals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    redis = MagicMock()
    redis_factory = MagicMock()
    redis_factory.from_url.return_value.__enter__.return_value = redis
    recurring_factory = create_autospec(CronScheduler)
    delayed_factory = create_autospec(RQScheduler)
    signals = MagicMock()
    run = MagicMock()
    monkeypatch.setattr(cron, "Redis", redis_factory)
    monkeypatch.setattr(cron, "CronScheduler", recurring_factory)
    monkeypatch.setattr(cron, "RQScheduler", delayed_factory)
    monkeypatch.setattr(cron, "signal", signals)
    monkeypatch.setattr(cron, "run_schedulers", run)
    monkeypatch.setattr(cron, "configure_rq_logging", MagicMock())

    cron.main()

    assert signals.call_args_list == [
        call(SIGINT, cron.request_stop),
        call(SIGTERM, cron.request_stop),
    ]
    registrations = recurring_factory.return_value.register.call_args_list
    assert [
        (args, kwargs["interval"], kwargs["name"]) for args, kwargs in registrations
    ] == [
        ((cron.queue_heartbeat, DEFAULT_QUEUE), 60, cron.QUEUE_HEARTBEAT_JOB),
        ((dispatch_outbox, DEFAULT_QUEUE), 5, OUTBOX_DISPATCH_JOB),
        (
            (purge_expired_idempotency_snapshots, DEFAULT_QUEUE),
            60,
            SNAPSHOT_CLEANUP_JOB,
        ),
    ]
    assert datetime.fromisoformat(cron.queue_heartbeat()).tzinfo == UTC
    delayed_factory.assert_called_once_with(WORKER_QUEUES, connection=redis)
    run.assert_called_once_with(
        recurring_factory.return_value, delayed_factory.return_value
    )
    with pytest.raises(StopRequested):
        cron.request_stop(SIGTERM, None)


@pytest.mark.parametrize("is_horse", [False, True])
def test_only_worker_parent_publishes_readiness(
    monkeypatch: pytest.MonkeyPatch, is_horse: bool
) -> None:
    now = datetime.now(UTC)
    monkeypatch.setattr(Worker, "heartbeat", MagicMock())
    consumer = object.__new__(worker.ArgusWorker)
    redis = create_autospec(Redis, instance=True)
    consumer.connection = redis
    consumer.last_heartbeat = now
    consumer._is_horse = is_horse

    consumer.heartbeat()

    if is_horse:
        redis.set.assert_not_called()
    else:
        redis.set.assert_called_once_with(
            WORKER_HEARTBEAT_KEY, now.isoformat(), ex=WORKER_HEARTBEAT_TTL
        )


@pytest.mark.parametrize("redis_available", [True, False])
def test_worker_entrypoint_starts_consumer_or_exits_on_connection_failure(
    monkeypatch: pytest.MonkeyPatch, redis_available: bool
) -> None:
    redis_factory = MagicMock()
    if not redis_available:
        redis_factory.from_url.side_effect = ConnectionError()
    consumer_factory = create_autospec(worker.ArgusWorker)
    monkeypatch.setattr(worker, "Redis", redis_factory)
    monkeypatch.setattr(worker, "ArgusWorker", consumer_factory)
    monkeypatch.setattr(worker, "configure_rq_logging", MagicMock())

    if redis_available:
        worker.main()
        consumer_factory.return_value.work.assert_called_once_with()
    else:
        with pytest.raises(SystemExit) as error:
            worker.main()
        assert error.value.code == 1
        consumer_factory.assert_not_called()


def test_queue_wait_distinguishes_waiting_jobs_from_empty_queues() -> None:
    redis = create_autospec(Redis, instance=True)
    pipeline = redis.pipeline.return_value.__enter__.return_value
    enqueued_at = datetime.now(UTC) - timedelta(seconds=30)
    pipeline.execute.side_effect = [
        [None] * (len(WORKER_QUEUES) - 1) + [b"queued-job"],
        [enqueued_at.strftime("%Y-%m-%dT%H:%M:%S.%fZ").encode()],
    ]

    (lag,) = QueueLag(redis).collect()

    assert [sample.labels["queue"] for sample in lag.samples] == list(WORKER_QUEUES)
    assert all(sample.value == 0 for sample in lag.samples[:-1])
    assert lag.samples[-1].value >= 30
    pipeline.lindex.assert_called_with(Queue(DEFAULT_QUEUE, connection=redis).key, 0)
    pipeline.hget.assert_called_once_with("rq:job:queued-job", "enqueued_at")

    pipeline.execute.side_effect = ConnectionError()
    assert list(QueueLag(redis).collect()) == []
