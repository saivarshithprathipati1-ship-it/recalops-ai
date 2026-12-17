"""Thread-safe rolling HTTP request measures; not database connections."""
from collections import deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic

@dataclass
class RequestMetrics:
    window_seconds: int = 60

    def __post_init__(self):
        self._lock = Lock()
        self._starts = deque()
        self._completed = deque()
        self._active = 0

    def _prune(self, now):
        while self._starts and self._starts[0] < now - self.window_seconds:
            self._starts.popleft()
        while self._completed and self._completed[0][0] < now - self.window_seconds:
            self._completed.popleft()

    def request_started(self):
        now = monotonic()
        with self._lock:
            self._prune(now)
            self._starts.append(now)
            self._active += 1
        return now

    def request_finished(self, error=False, started=None):
        now = monotonic()
        with self._lock:
            if started is None:
                return
            self._active = max(0, self._active - 1)
            self._completed.append((now, bool(error), max(0, now - started) * 1000))
            self._prune(now)

    def snapshot(self):
        now = monotonic()
        with self._lock:
            self._prune(now)
            n = len(self._completed)
            return {"window_seconds":self.window_seconds,"request_count":len(self._starts),
                    "completed_requests":n,
                    "error_rate":100 * sum(row[1] for row in self._completed)/n if n else None,
                    "response_time_ms":sum(row[2] for row in self._completed)/n if n else None,
                    "active_requests":self._active}
