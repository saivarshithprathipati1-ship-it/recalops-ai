"""Standalone one-minute telemetry worker.

Run with ``python -m backend.telemetry.worker``. Keeping this outside Flask
avoids duplicate workers caused by the development reloader.
"""

import logging
import math
import signal
import time

from backend.config import Config
from backend.telemetry.collector import TelemetryCollector
from backend.telemetry.storage import TelemetryStorage


def run(interval=None, retention=None):
    if not Config.TELEMETRY_COLLECTION_ENABLED:
        raise RuntimeError("Enable TELEMETRY_COLLECTION_ENABLED before starting collection.")
    interval = Config.TELEMETRY_INTERVAL_SECONDS if interval is None else interval
    retention = Config.TELEMETRY_RETENTION_RECORDS if retention is None else retention
    if isinstance(interval, bool) or not isinstance(interval, (int, float)) or not math.isfinite(interval) or interval < 1:
        raise ValueError("Telemetry interval must be a finite number of at least one second.")
    if type(retention) is not int or retention < 1:
        raise ValueError("Telemetry retention must be a positive integer.")
    stop = False

    def shutdown(*_):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    storage = (
        TelemetryStorage(Config.TELEMETRY_DB_PATH)
        if Config.TELEMETRY_DB_PATH
        else TelemetryStorage()
    )
    collector = TelemetryCollector(latency_target=Config.TELEMETRY_LATENCY_TARGET)
    logging.basicConfig(level=logging.INFO)
    while not stop:
        try:
            storage.save(collector.collect())
            storage.prune(retention)
        except Exception:
            logging.exception("Telemetry worker iteration failed")
        for _ in range(max(1, int(interval))):
            if stop:
                break
            time.sleep(1)


if __name__ == "__main__":
    run()
