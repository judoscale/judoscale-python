import json
import time
from datetime import datetime, timedelta, timezone
from typing import List
from unittest.mock import Mock

import redis.exceptions
import rq.utils as rq_utils
from pytest import approx, fixture, raises
from rq.job import Job

from judoscale.celery.collector import CeleryMetricsCollector
from judoscale.core.metric import Metric
from judoscale.core.metrics_store import MetricsStore
from judoscale.core.metrics_collectors import JobMetricsCollector, WebMetricsCollector
from judoscale.core.utilization_tracker import utilization_tracker
from judoscale.dramatiq.collector import DramatiqMetricsCollector
from judoscale.rq.collector import RQMetricsCollector


@fixture
def celery():
    redis = Mock()

    # Real redis-py returns a different shape per INFO section; emulate that
    # so the collector's `is_supported_redis_version` check and its broker
    # stats snapshot both find what they expect.
    def _info(section=None):
        if section == "clients":
            return {"connected_clients": 3, "maxclients": 40}
        return {"redis_version": "6.2.7"}

    redis.info.side_effect = _info
    celery = Mock()
    connection = Mock(transport=Mock(driver_name="redis"))
    connection.configure_mock(**{"channel.return_value": Mock(client=redis)})
    celery.configure_mock(**{"connection_for_read.return_value": connection})
    # Busy job tracking is on by default. No worker replies to the inspect
    # call unless a test says otherwise, so no busy metrics are reported.
    celery.control.inspect.return_value.active.return_value = None
    celery.control.mailbox.exchange.name = "celery.pidbox"
    redis.smembers.return_value = set()
    return celery


class TestWebMetricsCollector:
    @fixture(autouse=True)
    def run_around_tests(self):
        yield
        utilization_tracker.stop()

    def test_should_collect_web(self, web_all):
        assert WebMetricsCollector(web_all).should_collect

    def test_should_collect_worker(self, worker_all):
        assert WebMetricsCollector(worker_all, MetricsStore()).should_collect

    def test_add(self, web_all):
        collector = WebMetricsCollector(web_all, MetricsStore())
        metric = Metric.for_web(f"t={time.time():.3f}")
        collector.add(metric)
        assert collector.store.store == [metric]

    def test_collect(self, web_all):
        collector = WebMetricsCollector(web_all, MetricsStore())
        metric = Metric.for_web(f"t={time.time():.3f}")
        collector.add(metric)
        assert collector.collect() == [metric]
        assert collector.store.store == []

    def test_collect_with_utilization_tracker(self, web_all):
        utilization_tracker.start()
        collector = WebMetricsCollector(web_all, MetricsStore())

        time.sleep(0.001)
        collected_metrics = collector.collect()
        assert len(collected_metrics) == 1
        assert collected_metrics[0].measurement == "up"
        assert collected_metrics[0].value == 0
        assert collector.store.store == []

        utilization_tracker.incr()
        time.sleep(0.001)

        collected_metrics = collector.collect()
        assert len(collected_metrics) == 1
        assert collected_metrics[0].measurement == "up"
        assert collected_metrics[0].value > 0


class TestJobMetricsCollector:
    def test_raises_not_implemented_error(self, web_1):
        with raises(
            NotImplementedError,
            match="Implement `adapter_config` in a subclass.",
        ):
            assert JobMetricsCollector(web_1).should_collect

    def test_should_collect_web(self, web_1, monkeypatch):
        monkeypatch.setattr(JobMetricsCollector, "adapter_config", {"ENABLED": True})
        assert JobMetricsCollector(web_1).should_collect

    def test_should_collect_worker(self, worker_1, monkeypatch):
        monkeypatch.setattr(JobMetricsCollector, "adapter_config", {"ENABLED": True})
        assert JobMetricsCollector(worker_1).should_collect

    def test_should_not_collect_worker_2(self, heroku_worker_2, monkeypatch):
        monkeypatch.setattr(JobMetricsCollector, "adapter_config", {"ENABLED": True})
        assert not JobMetricsCollector(heroku_worker_2).should_collect

    def test_should_not_collect_scalingo_worker_2(self, scalingo_worker_2, monkeypatch):
        monkeypatch.setattr(JobMetricsCollector, "adapter_config", {"ENABLED": True})
        assert not JobMetricsCollector(scalingo_worker_2).should_collect

    def test_limit_max_queues_under_limit(self, web_1, monkeypatch):
        monkeypatch.setattr(JobMetricsCollector, "adapter_config", {"MAX_QUEUES": 2})
        collector = JobMetricsCollector(web_1)
        assert collector.limit_max_queues(["default", "high"]) == {"high", "default"}

    def test_limit_max_queues_over_limit(self, web_1, monkeypatch):
        monkeypatch.setattr(JobMetricsCollector, "adapter_config", {"MAX_QUEUES": 1})
        collector = JobMetricsCollector(web_1)
        assert collector.limit_max_queues(["default", "high"]) == {"high"}

    def test_queues_with_user_queues(self, web_1, monkeypatch):
        monkeypatch.setattr(
            JobMetricsCollector,
            "adapter_config",
            {"QUEUES": ["foo", "bar"], "MAX_QUEUES": 20},
        )
        collector = JobMetricsCollector(web_1)
        assert collector.queues == {"foo", "bar"}

    def test_queues_with_user_queues_and_max_queues(self, web_1, monkeypatch):
        monkeypatch.setattr(
            JobMetricsCollector,
            "adapter_config",
            {"QUEUES": ["three", "two", "one"], "MAX_QUEUES": 2},
        )
        collector = JobMetricsCollector(web_1)
        assert collector.queues == {"one", "two"}

    def test_queues_without_user_queues_with_max_queues(self, web_1, monkeypatch):
        monkeypatch.setattr(
            JobMetricsCollector,
            "adapter_config",
            {"QUEUES": [], "MAX_QUEUES": 2},
        )
        monkeypatch.setattr(JobMetricsCollector, "_queues", ["queues", "from", "redis"])
        collector = JobMetricsCollector(web_1)
        assert collector.queues == {"from", "redis"}


class TestCeleryMetricsCollector:
    def test_adapter_config(self, render_worker, celery):
        celery.connection_for_read().channel().client.scan_iter.return_value = []
        render_worker["CELERY"] = {
            "ENABLED": False,
            "QUEUES": ["foo", "bar"],
        }
        collector = CeleryMetricsCollector(render_worker, celery)
        assert collector.adapter_config == {
            "ENABLED": False,
            "QUEUES": ["foo", "bar"],
            "MAX_QUEUES": 20,
            "TRACK_BUSY_JOBS": True,
        }

    def test_incorrect_driver(self, worker_1, celery):
        celery.connection_for_read().transport.driver_name = "not_redis"
        with raises(NotImplementedError):
            CeleryMetricsCollector(worker_1, celery)

    def test_correct_driver(self, worker_1, celery):
        celery.connection_for_read().channel().client.scan_iter.return_value = []
        assert CeleryMetricsCollector(worker_1, celery) is not None

    def test_incorrect_redis_server_version(self, worker_1, celery):
        # Override the fixture's section-aware INFO so the version check
        # sees an unsupported version regardless of call arguments.
        celery.connection_for_read().channel().client.info.side_effect = (
            lambda *args, **kwargs: {"redis_version": "5.0.14"}
        )
        with raises(RuntimeError, match="Unsupported Redis server version"):
            CeleryMetricsCollector(worker_1, celery)

    def test_queues_empty(self, heroku_worker_1, celery):
        celery.connection_for_read().channel().client.scan_iter.return_value = [
            b"unacked",
            b"unacked_index",
        ]
        collector = CeleryMetricsCollector(heroku_worker_1, celery)
        assert collector.queues == set()

    def test_removing_various_celery_queues(self, heroku_worker_1, celery):
        celery.connection_for_read().channel().client.scan_iter.return_value = [
            b"unacked",
            b"unacked_index",
            b"_kombu.binding.celeryev",
            b"e752fa70-f772-3c04-b05d-79b2a79ce766.reply.celery.pidbox",
            b"user_queue",
        ]
        collector = CeleryMetricsCollector(heroku_worker_1, celery)
        assert collector.queues == set()

        collector.collect()  # scans for queues on first collect
        assert collector.queues == {"user_queue"}

    def test_collect_empty_queue(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = None
        redis_client.llen.return_value = 0

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics: List[Metric] = collector.collect()
        assert len(metrics) == 2
        qt_metrics = [m for m in metrics if m.measurement == "qt"]
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qt_metrics) == 1
        assert qt_metrics[0].value == approx(0, abs=1)
        assert qt_metrics[0].queue_name == "foo"
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 0

    def test_collect_missing_published_at(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = bytes(
            json.dumps({"id": "123abc", "properties": {}}), "utf-8"
        )
        redis_client.llen.return_value = 1

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()
        assert [m for m in metrics if m.measurement == "qt"] == []
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 1

    def test_collect_missing_published_at_and_id(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = bytes(
            json.dumps({"properties": {}}), "utf-8"
        )
        redis_client.llen.return_value = 1

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()
        assert [m for m in metrics if m.measurement == "qt"] == []
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 1

    def test_collect_response_error(self, worker_1, celery, caplog):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.side_effect = redis.exceptions.ResponseError
        redis_client.llen.return_value = 0

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()
        qt_metrics = [m for m in metrics if m.measurement == "qt"]
        assert len(qt_metrics) == 1
        assert qt_metrics[0].value == approx(0, abs=1)
        assert qt_metrics[0].queue_name == "foo"
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 0
        assert "Unable to get a task from queue: foo" in caplog.messages

    def test_collect_no_properties(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = bytes(json.dumps({"id": "123abc"}), "utf-8")
        redis_client.llen.return_value = 1

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()
        assert [m for m in metrics if m.measurement == "qt"] == []
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 1

    def test_collect(self, worker_1, celery):
        now = time.time()
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo", b"bar"]
        redis_client.lindex.return_value = bytes(
            json.dumps({"id": "123abc", "properties": {"published_at": now - 60}}),
            "utf-8",
        )
        redis_client.llen.return_value = 1

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()
        metrics = sorted(metrics, key=lambda m: (m.queue_name, m.measurement))

        assert len(metrics) == 4

        assert metrics[0].measurement == "qd"
        assert metrics[0].queue_name == "bar"
        assert metrics[0].value == 1

        assert metrics[1].measurement == "qt"
        assert metrics[1].queue_name == "bar"
        assert metrics[1].value == approx(60000, abs=100)

        assert metrics[2].measurement == "qd"
        assert metrics[2].queue_name == "foo"
        assert metrics[2].value == 1

        assert metrics[3].measurement == "qt"
        assert metrics[3].queue_name == "foo"
        assert metrics[3].value == approx(60000, abs=100)

    def test_collect_with_future_eta(self, worker_1, celery):
        now = time.time()
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo-eta"]
        redis_client.llen.return_value = 2
        redis_client.lindex.side_effect = [
            bytes(
                json.dumps(
                    {
                        "id": "123abc",
                        "headers": {
                            "eta": datetime.fromtimestamp(now + 60).isoformat(),
                        },
                        "properties": {
                            "published_at": now - 60,
                        },
                    }
                ),
                "utf-8",
            ),
            bytes(
                json.dumps({"id": "123abc", "properties": {"published_at": now - 30}}),
                "utf-8",
            ),
        ]

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()

        assert len(metrics) == 2

        qt_metrics = [m for m in metrics if m.measurement == "qt"]
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qt_metrics) == 1
        assert qt_metrics[0].queue_name == "foo-eta"
        assert qt_metrics[0].value == approx(30000, abs=100)
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo-eta"
        assert qd_metrics[0].value == 2

    def test_collect_with_past_eta(self, worker_1, celery):
        now = time.time()
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo-eta"]
        redis_client.llen.return_value = 1
        redis_client.lindex.side_effect = [
            bytes(
                json.dumps(
                    {
                        "id": "123abc",
                        "headers": {
                            "eta": datetime.fromtimestamp(now - 30).isoformat(),
                        },
                        "properties": {
                            "published_at": now - 60,
                        },
                    }
                ),
                "utf-8",
            )
        ]

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()

        assert len(metrics) == 2
        qt_metrics = [m for m in metrics if m.measurement == "qt"]
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qt_metrics) == 1
        assert qt_metrics[0].queue_name == "foo-eta"
        assert qt_metrics[0].value == approx(30000, abs=100)
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo-eta"
        assert qd_metrics[0].value == 1

    def test_collect_with_busy_jobs(self, worker_1, celery, monkeypatch):
        now = time.time()

        inspect = Mock()
        inspect.active.return_value = {
            "some_worker": [
                {
                    "name": "a_task",
                    "delivery_info": {"routing_key": "foo"},
                    "time_start": now - 30,
                },
                {
                    "name": "a_task",
                    "delivery_info": {"routing_key": "foo"},
                    "time_start": now - 600,
                },
            ],
            # Not yet accepted by the pool, so it has no start time.
            "other_worker": [
                {
                    "name": "a_task",
                    "delivery_info": {"routing_key": "foo"},
                    "time_start": None,
                }
            ],
        }

        monkeypatch.setattr(celery.control, "inspect", lambda **kwargs: inspect)
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = bytes(
            json.dumps({"properties": {"published_at": now - 60}}), "utf-8"
        )
        redis_client.llen.return_value = 1

        worker_1["CELERY"] = {"TRACK_BUSY_JOBS": True}
        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()

        assert len(metrics) == 4

        assert metrics[0].measurement == "busy"
        assert metrics[0].queue_name == "foo"
        assert metrics[0].value == 3

        assert metrics[1].measurement == "bt"
        assert metrics[1].queue_name == "foo"
        assert metrics[1].value == approx(600000, abs=100)

        assert metrics[2].measurement == "qt"
        assert metrics[2].queue_name == "foo"
        assert metrics[2].value == approx(60000, abs=100)

        assert metrics[3].measurement == "qd"
        assert metrics[3].queue_name == "foo"
        assert metrics[3].value == 1

    def test_collect_when_busy_jobs_fail(self, worker_1, celery, caplog):
        now = time.time()
        celery.control.inspect.return_value.active.side_effect = OSError("EOF")
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = bytes(
            json.dumps({"properties": {"published_at": now - 60}}), "utf-8"
        )
        redis_client.llen.return_value = 1

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()

        # Queue time and depth are still reported; busy is skipped, not zeroed.
        assert sorted(m.measurement for m in metrics) == ["qd", "qt"]
        assert "Unable to get busy jobs from Celery workers" in caplog.messages

    def test_busy_jobs_asks_only_bound_workers(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = None
        redis_client.llen.return_value = 0
        # kombu's record of each queue bound to the control exchange: routing
        # key, pattern and queue. Only `<name>.celery.pidbox` queues are
        # workers; anything else bound there must be ignored.
        redis_client.smembers.side_effect = lambda key: {
            "_kombu.binding.celery.pidbox": {
                b"\x06\x16\x06\x16w2@host.celery.pidbox",
                b"\x06\x16\x06\x16w1@host.celery.pidbox",
                b"\x06\x16\x06\x16somethingelse",
            }
        }.get(key, set())

        collector = CeleryMetricsCollector(worker_1, celery)
        collector.collect()

        # Naming the workers makes the inspect call return once both reply
        # instead of waiting out its timeout.
        assert celery.control.inspect.call_args.kwargs["destination"] == [
            "w1@host",
            "w2@host",
        ]

    def test_busy_jobs_zero_only_when_workers_reply(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = None
        redis_client.llen.return_value = 0
        active = celery.control.inspect.return_value.active

        # An idle worker replies with no tasks: busy is known to be 0.
        active.return_value = {"w1@host": []}
        collector = CeleryMetricsCollector(worker_1, celery)
        busy = [m for m in collector.collect() if m.measurement == "busy"]
        assert [(m.queue_name, m.value) for m in busy] == [("foo", 0)]

        # No worker replies (remote control disabled, or all blocked): busy is
        # unknown, so it is left out rather than reported as 0.
        active.return_value = None
        assert [m for m in collector.collect() if m.measurement == "busy"] == []

    def test_report_metadata_populates_after_collect(self, worker_1, celery, caplog):
        import logging

        caplog.set_level(logging.INFO, logger="judoscale")
        celery.connection_for_read().channel().client.scan_iter.return_value = []
        collector = CeleryMetricsCollector(worker_1, celery)
        assert collector.report_metadata == {}

        collector.collect()
        assert collector.report_metadata == {
            "celery-broker": {"connected_clients": 3, "maxclients": 40}
        }
        # Default fixture leaves 37 free connection slots, well above the
        # info threshold, so no broker log message should be emitted.
        assert not any(
            "Broker is near its connection limit" in record.message
            for record in caplog.records
        )

    def test_report_metadata_empty_when_info_raises(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = []

        # Constructor needs the version check to succeed; only break INFO
        # *after* the collector is built, on the broker-stats refresh call.
        collector = CeleryMetricsCollector(worker_1, celery)
        redis_client.info.side_effect = RuntimeError("connection reset")

        collector.collect()
        assert collector.report_metadata == {}

    def test_report_metadata_empty_when_info_missing_keys(self, worker_1, celery):
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = []

        collector = CeleryMetricsCollector(worker_1, celery)
        # Some managed Redis providers may strip keys from INFO clients;
        # in that case we report no broker block rather than half a one.
        redis_client.info.side_effect = lambda section=None: {}

        collector.collect()
        assert collector.report_metadata == {}

    def test_logs_when_broker_near_connection_limit(self, worker_1, celery, caplog):
        import logging

        caplog.set_level(logging.INFO, logger="judoscale")
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = []

        # 15 free slots == below the info threshold of 20.
        def _info(section=None):
            if section == "clients":
                return {"connected_clients": 25, "maxclients": 40}
            return {"redis_version": "6.2.7"}

        redis_client.info.side_effect = _info

        collector = CeleryMetricsCollector(worker_1, celery)
        collector.collect()

        assert any(
            "Broker is near its connection limit" in record.message
            and "25/40" in record.message
            for record in caplog.records
        )

    def test_collect_with_busy_jobs_and_user_defined_queues(
        self, worker_1, celery, monkeypatch
    ):
        # Freeze the clock so queue times don't depend on how long the test
        # takes to run (e.g. a garbage-collection pause). A whole second keeps
        # the millisecond math exact.
        now = float(int(time.time()))
        monkeypatch.setattr(time, "time", lambda: now)

        class FrozenDatetime(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.fromtimestamp(now, tz)

        monkeypatch.setattr("judoscale.core.metric.datetime", FrozenDatetime)

        inspect = Mock()
        inspect.active.return_value = {
            "some_worker": [{"name": "a_task", "delivery_info": {"routing_key": "foo"}}]
        }

        monkeypatch.setattr(celery.control, "inspect", lambda **kwargs: inspect)
        celery.connection_for_read().channel().client.scan_iter.return_value = [
            b"foo",
        ]

        def mock_lindex(queue, _):
            return {
                "bar": {},
                "foo": bytes(
                    json.dumps({"properties": {"published_at": now - 60}}), "utf-8"
                ),
            }[queue]

        redis_client = celery.connection_for_read().channel().client
        monkeypatch.setattr(redis_client, "lindex", mock_lindex)
        redis_client.llen.return_value = 1

        worker_1["CELERY"] = {"QUEUES": ["foo", "bar"], "TRACK_BUSY_JOBS": True}
        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()

        assert len(metrics) == 8
        values = {(m.queue_name, m.measurement): m.value for m in metrics}
        assert values == {
            ("bar", "busy"): 0,
            ("bar", "bt"): 0,
            ("bar", "qd"): 1,
            ("bar", "qt"): 0,
            ("foo", "busy"): 1,
            ("foo", "bt"): 0,
            ("foo", "qd"): 1,
            ("foo", "qt"): 60000,
        }

    def test_collect_queue_depth_read_fails(self, worker_1, celery, caplog):
        now = time.time()
        redis_client = celery.connection_for_read().channel().client
        redis_client.scan_iter.return_value = [b"foo"]
        redis_client.lindex.return_value = bytes(
            json.dumps({"properties": {"published_at": now - 60}}), "utf-8"
        )
        redis_client.llen.side_effect = redis.exceptions.ResponseError

        collector = CeleryMetricsCollector(worker_1, celery)
        metrics = collector.collect()

        assert [m for m in metrics if m.measurement == "qt"]
        assert [m for m in metrics if m.measurement == "qd"] == []
        assert "Unable to get queue depth for queue: foo" in caplog.messages


class TestDramatiqMetricsCollector:
    @fixture
    def dramatiq_broker(self):
        from dramatiq.brokers.redis import RedisBroker

        redis = Mock()
        broker = Mock(spec=RedisBroker)
        broker.client = redis
        broker.namespace = "dramatiq"
        return broker

    def test_adapter_config(self, render_worker, dramatiq_broker):
        dramatiq_broker.get_declared_queues.return_value = set()
        render_worker["DRAMATIQ"] = {
            "ENABLED": False,
            "QUEUES": ["foo", "bar"],
        }
        collector = DramatiqMetricsCollector(render_worker, dramatiq_broker)
        assert collector.adapter_config == {
            "ENABLED": False,
            "QUEUES": ["foo", "bar"],
            "MAX_QUEUES": 20,
        }

    def test_incorrect_broker(self, worker_1):
        broker = Mock(spec=[])  # No client attribute
        with raises(NotImplementedError, match="only supports the Redis broker"):
            DramatiqMetricsCollector(worker_1, broker)

    def test_correct_broker(self, worker_1, dramatiq_broker):
        dramatiq_broker.get_declared_queues.return_value = set()
        assert DramatiqMetricsCollector(worker_1, dramatiq_broker) is not None

    def test_queues_empty(self, heroku_worker_1, dramatiq_broker):
        dramatiq_broker.get_declared_queues.return_value = set()
        collector = DramatiqMetricsCollector(heroku_worker_1, dramatiq_broker)
        assert collector.queues == set()

    def test_queues(self, heroku_worker_1, dramatiq_broker):
        dramatiq_broker.get_declared_queues.return_value = {
            "default",
            "high-priority",
            "emails.notifications",
        }
        collector = DramatiqMetricsCollector(heroku_worker_1, dramatiq_broker)
        assert collector.queues == {"default", "high-priority", "emails.notifications"}

    def test_queues_with_config(self, heroku_worker_1, dramatiq_broker):
        dramatiq_broker.get_declared_queues.return_value = {
            "default",
            "high",
            "low",
        }
        heroku_worker_1["DRAMATIQ"] = {
            "QUEUES": ["high", "low"],
            "MAX_QUEUES": 20,
        }
        collector = DramatiqMetricsCollector(heroku_worker_1, dramatiq_broker)
        assert collector.queues == {"high", "low"}

    def test_collect_empty_queue(self, worker_1, dramatiq_broker):
        dramatiq_broker.get_declared_queues.return_value = {"foo"}
        dramatiq_broker.client.lindex.return_value = None

        collector = DramatiqMetricsCollector(worker_1, dramatiq_broker)
        metrics: List[Metric] = collector.collect()
        assert len(metrics) == 1
        assert metrics[0].value == approx(0, abs=1)
        assert metrics[0].queue_name == "foo"

    def test_collect_response_error(self, worker_1, dramatiq_broker, caplog):
        dramatiq_broker.get_declared_queues.return_value = {"foo"}
        dramatiq_broker.client.lindex.side_effect = redis.exceptions.ResponseError

        collector = DramatiqMetricsCollector(worker_1, dramatiq_broker)
        metrics = collector.collect()
        assert len(metrics) == 1
        assert metrics[0].value == approx(0, abs=1)
        assert metrics[0].queue_name == "foo"
        assert "Unable to get message from queue: foo" in caplog.messages

    def test_collect(self, worker_1, dramatiq_broker):
        now = time.time()
        dramatiq_broker.get_declared_queues.return_value = {"foo", "bar"}
        # lindex returns a message ID from the queue list
        dramatiq_broker.client.lindex.return_value = b"abc123"
        # hget returns the message data from the .msgs hash
        dramatiq_broker.client.hget.return_value = bytes(
            json.dumps({"message_timestamp": int((now - 60) * 1000)}),
            "utf-8",
        )

        collector = DramatiqMetricsCollector(worker_1, dramatiq_broker)
        metrics = collector.collect()
        metrics = sorted(metrics, key=lambda m: m.queue_name)

        assert len(metrics) == 2

        assert metrics[0].measurement == "qt"
        assert metrics[0].queue_name == "bar"
        assert metrics[0].value == approx(60000, abs=100)

        assert metrics[1].measurement == "qt"
        assert metrics[1].queue_name == "foo"
        assert metrics[1].value == approx(60000, abs=100)

    def stub_queues(self, broker, queues):
        # Maps each queue key to its message IDs, oldest first, and their ages in
        # seconds. Dramatiq appends new messages to the end of the list.
        now = time.time()
        broker.get_declared_queues.return_value = {"foo"}
        broker.client.lindex.side_effect = lambda key, index: (
            list(queues[key])[index].encode() if key in queues else None
        )
        broker.client.hget.side_effect = lambda key, message_id: json.dumps(
            {"message_timestamp": int((now - queues[key[:-5]][message_id]) * 1000)}
        ).encode()

    def test_collect_oldest_message(self, worker_1, dramatiq_broker):
        self.stub_queues(
            dramatiq_broker, {"dramatiq:foo": {"oldest": 60, "newer": 30, "newest": 1}}
        )

        metrics = DramatiqMetricsCollector(worker_1, dramatiq_broker).collect()

        assert len(metrics) == 1
        assert metrics[0].queue_name == "foo"
        assert metrics[0].value == approx(60000, abs=1000)

    def test_collect_from_broker_namespace(self, worker_1, dramatiq_broker):
        dramatiq_broker.namespace = "custom"
        self.stub_queues(
            dramatiq_broker, {"custom:foo": {"abc": 60}, "dramatiq:foo": {"def": 30}}
        )

        metrics = DramatiqMetricsCollector(worker_1, dramatiq_broker).collect()

        assert len(metrics) == 1
        assert metrics[0].queue_name == "foo"
        assert metrics[0].value == approx(60000, abs=1000)

    def test_collect_missing_message_timestamp(self, worker_1, dramatiq_broker):
        dramatiq_broker.get_declared_queues.return_value = {"foo"}
        dramatiq_broker.client.lindex.return_value = b"abc123"
        dramatiq_broker.client.hget.return_value = bytes(
            json.dumps({"queue_name": "foo"}), "utf-8"
        )

        collector = DramatiqMetricsCollector(worker_1, dramatiq_broker)
        metrics = collector.collect()
        # When message_timestamp is missing, we report 0 latency (current time)
        assert len(metrics) == 1
        assert metrics[0].value == approx(0, abs=1)
        assert metrics[0].queue_name == "foo"


class TestRQMetricsCollector:
    def test_adapter_config(self, render_worker):
        render_worker["RQ"] = {
            "ENABLED": False,
            "QUEUES": ["foo", "bar"],
        }
        collector = RQMetricsCollector(render_worker, Mock())
        assert collector.adapter_config == {
            "ENABLED": False,
            "QUEUES": ["foo", "bar"],
            "MAX_QUEUES": 20,
            "TRACK_BUSY_JOBS": True,
        }

    def test_no_queues(self, worker_1):
        redis = Mock()
        redis.smembers.return_value = []
        collector = RQMetricsCollector(worker_1, redis)
        assert collector.queues == set()

    def test_queues(self, worker_1):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]

        collector = RQMetricsCollector(worker_1, redis)
        assert collector.queues == {"foo"}

    def test_collect_empty_queue(self, worker_1):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        redis.zrangebyscore.return_value = []
        redis.pipeline.return_value.execute.return_value = []
        redis.lrange.return_value = []
        redis.llen.return_value = 0

        collector = RQMetricsCollector(worker_1, redis)
        metrics: List[Metric] = collector.collect()
        assert len(metrics) == 4
        qt_metrics = [m for m in metrics if m.measurement == "qt"]
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qt_metrics) == 1
        assert qt_metrics[0].value == approx(0, abs=1)
        assert qt_metrics[0].queue_name == "foo"
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 0

    def test_collect_response_error(self, worker_1, caplog):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        redis.zrangebyscore.return_value = []
        redis.pipeline.return_value.execute.return_value = []
        redis.lrange.side_effect = redis.exceptions.ResponseError
        redis.llen.return_value = 0

        collector = RQMetricsCollector(worker_1, redis)
        metrics = collector.collect()
        qt_metrics = [m for m in metrics if m.measurement == "qt"]
        assert len(qt_metrics) == 1
        assert qt_metrics[0].value == approx(0, abs=1)
        assert qt_metrics[0].queue_name == "foo"
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qd_metrics) == 1
        assert qd_metrics[0].value == 0
        assert "Unable to get a task from queue: foo" in caplog.messages

    def test_collect(self, worker_1):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        redis.zrangebyscore.return_value = []
        redis.pipeline.return_value.execute.return_value = []
        redis.lrange.return_value = [b"123"]
        redis.llen.return_value = 1
        redis.hgetall.return_value = {
            # Simulate a job that was enqueued 1 minute ago
            b"enqueued_at": rq_utils.utcformat(
                datetime.now(tz=timezone.utc).replace(tzinfo=None)
                - timedelta(minutes=1)
            ).encode(),
            # Job origin has to match the queue name
            b"origin": b"foo",
            # Job data key is required but can be empty
            b"data": b"",
        }

        collector = RQMetricsCollector(worker_1, redis)
        metrics: List[Metric] = collector.collect()
        assert len(metrics) == 4
        qt_metrics = [m for m in metrics if m.measurement == "qt"]
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qt_metrics) == 1
        assert qt_metrics[0].value == approx(60000, abs=100)
        assert qt_metrics[0].queue_name == "foo"
        assert len(qd_metrics) == 1
        assert qd_metrics[0].measurement == "qd"
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 1

    def test_collect_missing_enqueued_at(self, worker_1):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        redis.zrangebyscore.return_value = []
        redis.pipeline.return_value.execute.return_value = []
        redis.lrange.return_value = [b"123"]
        redis.llen.return_value = 1
        redis.hgetall.return_value = {
            b"origin": b"foo",
            b"data": b"",
        }

        collector = RQMetricsCollector(worker_1, redis)
        metrics = collector.collect()

        assert [m for m in metrics if m.measurement == "qt"] == []
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qd_metrics) == 1
        assert qd_metrics[0].queue_name == "foo"
        assert qd_metrics[0].value == 1

    def test_collect_with_busy_job_tracking(self, worker_1):
        now = datetime.now(tz=timezone.utc).replace(tzinfo=None)
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        # RQ 2 registry entries are `<job_id>:<execution_id>`; RQ 1 job IDs.
        redis.zrangebyscore.return_value = [b"job1:exec1", b"job2:exec2", b"job3"]
        # The jobs started 1 and 10 minutes ago; the third hasn't saved a start.
        redis.pipeline.return_value.execute.return_value = [
            rq_utils.utcformat(now - timedelta(minutes=1)).encode(),
            rq_utils.utcformat(now - timedelta(minutes=10)).encode(),
            None,
        ]
        redis.lrange.return_value = [b"123"]
        redis.llen.return_value = 1
        redis.hgetall.return_value = {
            # Simulate a job that was enqueued 1 minute ago
            b"enqueued_at": rq_utils.utcformat(now - timedelta(minutes=1)).encode(),
            # Job origin has to match the queue name
            b"origin": b"foo",
            # Job data key is required but can be empty
            b"data": b"",
        }

        collector = RQMetricsCollector(worker_1, redis)
        metrics: List[Metric] = collector.collect()

        assert len(metrics) == 4

        assert metrics[0].measurement == "busy"
        assert metrics[0].queue_name == "foo"
        assert metrics[0].value == 3

        assert metrics[1].measurement == "bt"
        assert metrics[1].queue_name == "foo"
        assert metrics[1].value == approx(600000, abs=100)

        # Reads only unexpired jobs, without RQ's registry cleanup writes.
        key, min_score, max_score = redis.zrangebyscore.call_args.args
        assert key == "rq:wip:foo"
        assert float(min_score.lstrip("(")) == approx(time.time(), abs=5)
        assert max_score == "+inf"
        redis.zremrangebyscore.assert_not_called()
        hgets = redis.pipeline.return_value.hget.call_args_list
        assert [c.args for c in hgets] == [
            (Job.key_for("job1"), "started_at"),
            (Job.key_for("job2"), "started_at"),
            (Job.key_for("job3"), "started_at"),
        ]

        assert metrics[2].measurement == "qt"
        assert metrics[2].queue_name == "foo"
        assert metrics[2].value == approx(60000, abs=100)

        assert metrics[3].measurement == "qd"
        assert metrics[3].queue_name == "foo"
        assert metrics[3].value == 1

    def test_collect_busy_time_without_running_jobs(self, worker_1):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        redis.zrangebyscore.return_value = []
        redis.pipeline.return_value.execute.return_value = []
        redis.lrange.return_value = []
        redis.llen.return_value = 0

        metrics = RQMetricsCollector(worker_1, redis).collect()

        busy = {
            m.measurement: m.value for m in metrics if m.measurement in ("busy", "bt")
        }
        assert busy == {"busy": 0, "bt": 0}

    def test_collect_queue_depth_read_fails(self, worker_1, caplog):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        redis.zrangebyscore.return_value = []
        redis.pipeline.return_value.execute.return_value = []
        redis.lrange.return_value = [b"123"]
        redis.llen.side_effect = redis.exceptions.ResponseError
        redis.hgetall.return_value = {
            b"enqueued_at": rq_utils.utcformat(
                datetime.now(tz=timezone.utc).replace(tzinfo=None)
                - timedelta(minutes=1)
            ).encode(),
            b"origin": b"foo",
            b"data": b"",
        }

        collector = RQMetricsCollector(worker_1, redis)
        metrics = collector.collect()

        assert [m for m in metrics if m.measurement == "qt"]
        assert [m for m in metrics if m.measurement == "qd"] == []
        assert "Unable to get queue depth for queue: foo" in caplog.messages

    def test_collect_busy_jobs_read_fails(self, worker_1, caplog):
        redis = Mock()
        redis.smembers.return_value = [b"rq:queue:foo"]
        redis.zrangebyscore.side_effect = redis.exceptions.ResponseError
        redis.lrange.return_value = []
        redis.llen.return_value = 3

        collector = RQMetricsCollector(worker_1, redis)
        metrics = collector.collect()

        # An unknown busy count is omitted rather than reported as 0.
        assert [m for m in metrics if m.measurement in ("busy", "bt")] == []
        assert [m for m in metrics if m.measurement == "qt"]
        qd_metrics = [m for m in metrics if m.measurement == "qd"]
        assert len(qd_metrics) == 1
        assert qd_metrics[0].value == 3
        assert "Unable to get busy jobs for queue: foo" in caplog.messages
