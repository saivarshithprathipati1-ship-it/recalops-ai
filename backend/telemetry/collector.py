import json
import time
import platform
import urllib.request

from pathlib import Path
from datetime import datetime, timezone

import psutil


class TelemetryCollector:

    def __init__(self, disk_path=None, latency_target=None, request_metrics=None):

        self.disk_path = (
            disk_path or Path.home().anchor
        )
        self.latency_target = latency_target
        self.request_metrics = request_metrics

    def _measure_latency(self):
        if not self.latency_target:
            return None
        started = time.monotonic()
        try:
            request = urllib.request.Request(self.latency_target, method="HEAD")
            with urllib.request.urlopen(request, timeout=2):
                pass
            return round((time.monotonic() - started) * 1000, 2)
        except Exception:
            return None

    # Collect live system metrics

    def collect(self, interval=1.0):

        if not 0.1 <= interval <= 10:

            raise ValueError(
                "Interval must be between 0.1 and 10 seconds."
            )

        # Network counters before measurement

        network_before = psutil.net_io_counters()

        start_time = time.monotonic()

        # Measure CPU over the sampling interval

        cpu_usage = psutil.cpu_percent(
            interval=interval
        )

        network_after = psutil.net_io_counters()

        elapsed = time.monotonic() - start_time

        # Memory and disk information

        memory = psutil.virtual_memory()

        disk = psutil.disk_usage(
            self.disk_path
        )

        # Network transfer speeds

        upload_speed = max(
            0,
            network_after.bytes_sent
            - network_before.bytes_sent
        ) / elapsed

        download_speed = max(
            0,
            network_after.bytes_recv
            - network_before.bytes_recv
        ) / elapsed

        # System uptime

        uptime = max(
            0,
            time.time() - psutil.boot_time()
        )

        application = self.request_metrics.snapshot() if self.request_metrics else {}
        # Construct telemetry response

        telemetry = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "data_source": "live_system",

            "system": {
                "operating_system": platform.system(),

                "cpu_cores": psutil.cpu_count(
                    logical=False
                ),

                "logical_processors": psutil.cpu_count(
                    logical=True
                ),

                "uptime_seconds": round(uptime, 2),

                "process_count": len(psutil.pids())
            },

            "metrics": {
                "cpu_usage": round(
                    cpu_usage, 2
                ),

                "memory_usage": round(
                    memory.percent, 2
                ),

                "disk_usage": round(
                    disk.percent, 2
                ),

                "network_latency": self._measure_latency(),

                "active_connections": None,

                "request_count": application.get("request_count"),
                "error_rate": application.get("error_rate"),
                "response_time": application.get("response_time_ms"),
                "active_requests": application.get("active_requests")
            },

            "memory": {
                "total_gb": round(
                    memory.total / (1024 ** 3), 2
                ),

                "available_gb": round(
                    memory.available / (1024 ** 3), 2
                ),

                "used_gb": round(
                    memory.used / (1024 ** 3), 2
                )
            },

            "disk": {
                "total_gb": round(
                    disk.total / (1024 ** 3), 2
                ),

                "used_gb": round(
                    disk.used / (1024 ** 3), 2
                ),

                "free_gb": round(
                    disk.free / (1024 ** 3), 2
                )
            },

            "network": {
                "bytes_sent": network_after.bytes_sent,

                "bytes_received": network_after.bytes_recv,

                "upload_kbps": round(
                    upload_speed * 8 / 1000, 2
                ),

                "download_kbps": round(
                    download_speed * 8 / 1000, 2
                )
            },

        }
        required = ("cpu_usage", "memory_usage", "disk_usage", "network_latency",
                    "error_rate", "response_time", "active_connections", "request_count")
        missing = [key for key in required if telemetry["metrics"].get(key) is None]
        telemetry["missing_ml_metrics"] = missing
        telemetry["ml_ready"] = not missing
        return telemetry


# Test telemetry collection

if __name__ == "__main__":

    print("=" * 60)
    print("RecallOPS AI - Live Telemetry Engine")
    print("=" * 60)

    collector = TelemetryCollector()

    telemetry = collector.collect()

    print(
        json.dumps(
            telemetry,
            indent=4
        )
    )

    print("\nTelemetry collected successfully.")
