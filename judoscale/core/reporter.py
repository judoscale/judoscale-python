import os
import threading
import time
from platform import python_version
from typing import List

import requests

from judoscale.core.adapter import Adapter, AdapterInfo
from judoscale.core.config import Config, config
from judoscale.core.logger import logger
from judoscale.core.metric import Metric
from judoscale.core.metrics_collectors import Collector


class Reporter:
    """
    A reporter that collects metrics from all registered collectors and reports
    them to the Judoscale API.
    """

    def __init__(self, config: Config):
        self.config = config
        self._thread = None
        self.booted_at = None
        self._running = False
        self._lock = threading.Lock()
        self._stopevent = threading.Event()
        self.collectors: List[Collector] = []
        self.adapters: List[Adapter] = []

        self.adapters.append(
            Adapter(
                identifier="judoscale-python",
                adapter_info=AdapterInfo(runtime_version=python_version()),
            )
        )

    def add_adapter(self, adapter: Adapter):
        """
        Add an adapter to the reporter.

        If the adapter has a metrics collector, it will be added to the list of
        collectors.
        """
        self.adapters.append(adapter)

        if adapter.metrics_collector:
            self.collectors.append(adapter.metrics_collector)

    def start(self):
        if not self.config.is_enabled:
            logger.info("Reporter not started: API_BASE_URL not set")
            return

        if self.config["PLATFORM"].is_ephemeral_instance:
            logger.info("Reporter not started: in an ephemeral container")
            return

        logger.info(f"Starting reporter for process {self.pid}")
        self.booted_at = int(time.time())
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def ensure_running(self):
        try:
            with self._lock:
                if not self.is_running:
                    return self.start()
        except Exception as e:
            logger.warning(f"{e.args} - No reporter has initiated")
            pass

    def stop(self):
        self._stopevent.set()
        self._running = False

    @property
    def is_running(self):
        return self._thread and self._thread.is_alive()

    @property
    def pid(self) -> int:
        return os.getpid()

    def _run_loop(self):
        while self.is_running:
            # NOTE: we used to report metrics immediately after the process
            # started, but this caused issues with Celery and Celery Beat
            # when TRACK_BUSY_JOBS was enabled.
            # Instead, we now wait for the first interval to pass before
            # reporting metrics.
            time.sleep(self.config["REPORT_INTERVAL_SECONDS"])

            # Catch absolutely anything so the reporter thread survives
            # transient/unexpected errors and keeps trying on the next
            # interval. Without this, a single bad cycle silently
            # disables all metric reporting until the process restarts.
            try:
                self._report_metrics()
            except Exception as e:
                logger.exception(f"Reporter cycle failed, will retry: {e}")

            if self._stopevent.is_set():
                break

        logger.info(f"{self.pid} reports completed before exiting.")

    @property
    def all_metrics(self) -> List[Metric]:
        """
        Return a list of all metrics collected by all collectors.

        A failing collector is logged and skipped so that one collector's
        error doesn't suppress metrics from the others.
        """
        metrics = []
        for collector in self.collectors:
            try:
                metrics.extend(collector.collect())
            except Exception as e:
                logger.exception(
                    f"Collector {type(collector).__name__} failed to "
                    f"collect metrics, skipping this cycle: {e}"
                )
        return metrics

    TRANSIENT_ERRORS = (
        requests.ConnectionError,
        requests.Timeout,
    )

    MAX_RETRIES = 3

    def _report_metrics(self) -> None:
        report = self._build_report(self.all_metrics)
        url = f"{self.config['API_BASE_URL']}/v3/reports"
        metrics_length = len(report["metrics"])
        pid = report["pid"]

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.debug(
                    f"Posting {metrics_length} metrics from {pid} "
                    f"to Judoscale adapter API {url}"
                )
                response = requests.post(url, timeout=5, json=report)
                response.raise_for_status()
                return
            except self.TRANSIENT_ERRORS:
                if attempt < self.MAX_RETRIES:
                    time.sleep(0.25 * (2 ** (attempt - 1)))
                else:
                    logger.warning(
                        f"Could not connect to {url} "
                        f"after {self.MAX_RETRIES} attempts"
                    )
            except requests.RequestException as e:
                logger.warning("Adapter API request failed - {}".format(e))
                return

    def _build_report(self, metrics: List[Metric]):
        return {
            "container": self.config["PLATFORM"].container,
            "pid": self.pid,
            "config": self.config.for_report,
            "adapters": dict(adapter.as_tuple for adapter in self.adapters),
            "metrics": [metric.as_tuple for metric in metrics],
            "metadata": self._collect_report_metadata(),
        }

    def _collect_report_metadata(self) -> dict:
        """Merge `report_metadata` from all collectors into a flat dict."""
        metadata = {}
        for collector in self.collectors:
            extra = getattr(collector, "report_metadata", None) or {}
            metadata.update(extra)
        if self.booted_at is not None:
            metadata["booted_at"] = self.booted_at
        return metadata


reporter = Reporter(config=config)
