import logging
import os
from collections import UserDict
from typing import Mapping

from judoscale.core.logger import logger
from judoscale.core.platform import Platform

DEFAULTS = {
    "LOG_LEVEL": "WARN",
    "REPORT_INTERVAL_SECONDS": 10,
    "MAX_REQUEST_SIZE_BYTES": 100_000,
}


class Config(UserDict):
    def __init__(self, platform: Platform, env: Mapping):
        initialdata = dict(
            DEFAULTS,
            PLATFORM=platform,
            API_BASE_URL=env.get("JUDOSCALE_URL"),
        )

        for key in {"RQ", "CELERY"}:
            if key in env:
                initialdata[key] = env[key]

        initialdata["LOG_LEVEL"] = env.get(
            "JUDOSCALE_LOG_LEVEL", env.get("LOG_LEVEL", initialdata["LOG_LEVEL"])
        )

        # Legacy Render services not using JUDOSCALE_URL derive the API url from
        # the platform.
        if not initialdata["API_BASE_URL"]:
            initialdata["API_BASE_URL"] = platform.default_api_base_url

        super().__init__(initialdata)
        self._prepare_logging()

    @classmethod
    def initialize(cls, env: Mapping = os.environ):
        return cls(Platform.detect(env), env)

    @property
    def is_enabled(self) -> bool:
        return bool(self["API_BASE_URL"])

    def update(self, new_config: Mapping):
        for k, v in new_config.items():
            k = k.upper()
            if k in self and isinstance(self[k], dict) and isinstance(v, dict):
                self[k].update(v)
            else:
                self[k] = v
        self._coerce_max_request_size_bytes()
        self._prepare_logging()

    def merge(self, new_config: Mapping):
        logger.warning("Config.merge() is deprecated. Use Config.update() instead.")
        self.update(new_config)

    @property
    def for_report(self):
        # Only include the config options we want to include in the report
        return {
            "log_level": self["LOG_LEVEL"],
            "report_interval_seconds": self["REPORT_INTERVAL_SECONDS"],
            "max_request_size_bytes": self["MAX_REQUEST_SIZE_BYTES"],
        }

    def _coerce_max_request_size_bytes(self):
        # Metric.for_web compares this to every request's size, so a value of
        # the wrong type would fail every request.
        value = self["MAX_REQUEST_SIZE_BYTES"]

        if value is None or value is False:
            # False turns the cutoff off, as in Ruby.
            self["MAX_REQUEST_SIZE_BYTES"] = None
        elif isinstance(value, int) and not isinstance(value, bool):
            pass
        elif isinstance(value, str) and value.strip().isdigit():
            self["MAX_REQUEST_SIZE_BYTES"] = int(value)
        else:
            default = DEFAULTS["MAX_REQUEST_SIZE_BYTES"]
            logger.warning(
                f"Invalid MAX_REQUEST_SIZE_BYTES {value!r}, using {default}. "
                "Set it to a number of bytes, or None to count every request."
            )
            self["MAX_REQUEST_SIZE_BYTES"] = default

    def _prepare_logging(self):
        value = self["LOG_LEVEL"]
        log_level = logging.getLevelName(value.upper())
        if not isinstance(log_level, int):
            # LOG_LEVEL is often set for the app itself, with a level that
            # Python's logging doesn't know, such as "trace".
            self["LOG_LEVEL"] = DEFAULTS["LOG_LEVEL"]
            log_level = logging.getLevelName(self["LOG_LEVEL"])
        logger.setLevel(log_level)

        if not logger.handlers:
            stdout_handler = logging.StreamHandler()
            fmt = "%(levelname)s - [%(name)s] %(message)s"
            stdout_handler.setFormatter(logging.Formatter(fmt))
            logger.addHandler(stdout_handler)

        if self["LOG_LEVEL"] != value:
            logger.warning(f"Unknown LOG_LEVEL {value!r}, using {self['LOG_LEVEL']}.")


config = Config.initialize()
