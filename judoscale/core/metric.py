import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Tuple, Union

from judoscale.core.config import Config
from judoscale.core.config import config as judoconfig
from judoscale.core.logger import logger

# Adapted from https://github.com/scoutapp/scout_apm_python/blob/86d14920a59a7a3b5dfffe680586646ee29bdd7a/src/scout_apm/core/web_requests.py#L139-L162 # noqa: E501
# Cutoff epoch is used for determining ambiguous timestamp boundaries
CUTOFF_EPOCH_MS = time.mktime((2000, 1, 1, 0, 0, 0, 0, 0, 0)) * 1000
CUTOFF_EPOCH_US = CUTOFF_EPOCH_MS * 1000
CUTOFF_EPOCH_NS = CUTOFF_EPOCH_US * 1000


def convert_ambiguous_timestamp_to_ms(timestamp: float) -> int:
    """
    Convert an ambiguous float timestamp that could be in nanoseconds,
    microseconds, milliseconds, or seconds to nanoseconds.
    Return None for values in the more than 10 years ago.
    """
    if timestamp > CUTOFF_EPOCH_NS:
        return int(timestamp / 1_000_000.0)
    elif timestamp > CUTOFF_EPOCH_US:
        return int(timestamp / 1_000.0)
    elif timestamp > CUTOFF_EPOCH_MS:
        return int(timestamp)
    else:
        return int(timestamp * 1_000.0)


@dataclass
class Metric:
    timestamp: float  # Unix timestamp in fractional seconds
    value: int
    queue_name: Optional[str] = None
    measurement: str = "qt"

    @property
    def as_tuple(self) -> Tuple[int, int, str, Optional[str]]:
        """
        Return a tuple of the metric's timestamp, value, measurement and queue.
        """
        return (
            round(self.timestamp),
            self.value,
            self.measurement,
            self.queue_name,
        )

    @classmethod
    def new(cls, start_ms: int, **kwargs) -> "Metric":
        """
        Create a new Metric instance.

        start_ms:
            The start time the request or background job in milliseconds.
        """
        now = datetime.now(timezone.utc).timestamp()
        latency_ms = max(0, int(now * 1000) - start_ms)
        return cls(timestamp=now, value=latency_ms, **kwargs)

    @classmethod
    def for_web(
        cls,
        header_value: str,
        content_length: Optional[Union[int, str]] = None,
        config: Optional[Config] = None,
    ) -> Optional["Metric"]:
        """
        Parse the X-Request-Start header value and return a Metric instance.

        There are several variants of this header. We handle these:
          - nanoseconds (Render)
          - microseconds (???)
          - milliseconds (Heroku)
          - fractional seconds (NGINX)
          - preceeding "t=" (NGINX)

        Calculate how long a request has been waiting to be handled, log and
        return a Metric instance.

        Return None when the request's Content-Length is over the config's
        MAX_REQUEST_SIZE_BYTES. Some web servers, such as waitress, read the
        whole request body before they call the app, so a slow upload of a
        large body shows up as queue time that says nothing about capacity.

        content_length:
            The request's Content-Length header, as a string or an int.

        config:
            The Judoscale config to read settings from. Defaults to
            Judoscale's own.
        """

        if config is None:
            config = judoconfig

        try:
            request_size = int(content_length or 0)
        except ValueError:
            request_size = 0

        max_request_size_bytes = config["MAX_REQUEST_SIZE_BYTES"]
        if max_request_size_bytes is not None and request_size > max_request_size_bytes:
            return None

        if header_value.startswith("t="):
            header_value = header_value[2:]

        if not header_value or not header_value[0].isdigit():
            return None

        try:
            start_ms = convert_ambiguous_timestamp_to_ms(float(header_value))
        except (ValueError, OverflowError):
            # Not a number, or one that's too large, which float() reads as inf.
            return None

        logger.debug(f"START X {start_ms}")
        metric = Metric.new(start_ms=start_ms)
        logger.debug(f"queue_time={metric.value}ms")
        return metric

    @classmethod
    def for_web_app_time(cls, start: float, end: float = None):
        """
        Calculate the elapsed time in milliseconds from the given `start`,
        log and return the app time Metric instance.

        start:
            The request start time, using monotonic time: `time.monotonic()`
        """
        if end == None:
            end = time.monotonic()
        app_time = int((end - start) * 1000)
        logger.debug(f"app_time={app_time}ms")
        return Metric(measurement="at", value=app_time, timestamp=time.time())

    @classmethod
    def for_web_utilization_pct(cls, utilization_pct: int):
        """
        Log and return Metric instance for utilization percentage
        """
        logger.debug(f"utilization_pct={utilization_pct}")
        return Metric(measurement="up", value=utilization_pct, timestamp=time.time())

    @classmethod
    def for_queue(cls, queue_name: str, oldest_job_ts: Optional[float]) -> "Metric":
        """
        Calculate how long the oldest job in a queue has been waiting to be
        handled, log and return a Metric instance. The value is 0 when the
        queue is empty.

        queue_name:
            The name of the queue.

        oldest_job_ts:
            The Unix timestamp of the oldest job in the queue, or None.
        """
        if oldest_job_ts is None:
            metric = cls(queue_name=queue_name, value=0, timestamp=time.time())
        else:
            metric = Metric.new(
                start_ms=int(oldest_job_ts * 1000), queue_name=queue_name
            )
        logger.debug(f"queue_name={queue_name}, queue_time={metric.value}ms")
        return metric

    @classmethod
    def for_busy_queue(cls, queue_name: str, busy_jobs: int) -> "Metric":
        """
        Log and return a Metric instance for the number of jobs being processed
        for a given queue.

        queue_name:
            The name of the queue.

        busy_jobs:
            The number of jobs being processed for the given queue.
        """
        metric = Metric(
            measurement="busy",
            queue_name=queue_name,
            value=busy_jobs,
            timestamp=time.time(),
        )
        logger.debug(f"queue_name={queue_name}, busy_jobs={metric.value}")
        return metric

    @classmethod
    def for_busy_time(
        cls, queue_name: str, oldest_job_start_ts: Optional[float]
    ) -> "Metric":
        """
        Calculate how long the longest-running job in a queue has been running,
        log and return a Metric instance. The value is 0 when no job is running.

        queue_name:
            The name of the queue.

        oldest_job_start_ts:
            The Unix timestamp when the longest-running job started, or None.
        """
        if oldest_job_start_ts is None:
            metric = cls(
                measurement="bt", queue_name=queue_name, value=0, timestamp=time.time()
            )
        else:
            metric = Metric.new(
                start_ms=int(oldest_job_start_ts * 1000),
                queue_name=queue_name,
                measurement="bt",
            )
        logger.debug(f"queue_name={queue_name}, busy_time={metric.value}ms")
        return metric

    @classmethod
    def for_queue_depth(cls, queue_name: str, depth: int) -> "Metric":
        """
        Log and return a Metric instance for the number of jobs waiting in a
        queue's ready list.

        queue_name:
            The name of the queue.

        depth:
            The number of jobs in the queue's ready list.
        """
        metric = Metric(
            measurement="qd",
            queue_name=queue_name,
            value=int(depth),
            timestamp=time.time(),
        )
        logger.debug(f"queue_name={queue_name}, queue_depth={metric.value}")
        return metric
