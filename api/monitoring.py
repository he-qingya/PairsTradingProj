"""Basic health monitoring for the engine: request counts, error counts and latency per endpoint.

Kept in memory (it resets when the server restarts), which is enough to answer "is it up, is it
slow, is it failing?" on /health and /metrics. A GitHub Actions job pings /health on a schedule
(.github/workflows/engine-monitor.yml) and fails, which emails the repo owner, if it is down.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

STARTED = time.time()


class Monitor:
    def __init__(self, keep: int = 500):
        self._lock = threading.Lock()
        self.requests = defaultdict(int)
        self.errors = defaultdict(int)          # 5xx: our fault
        self.rejected = defaultdict(int)        # 4xx: bad input or rate limit
        self.latency = defaultdict(lambda: deque(maxlen=keep))  # seconds, most recent `keep`
        self.last_error: dict | None = None

    def record(self, route: str, status: int, seconds: float) -> None:
        with self._lock:
            self.requests[route] += 1
            self.latency[route].append(seconds)
            if status >= 500:
                self.errors[route] += 1
            elif status >= 400:
                self.rejected[route] += 1

    def note_error(self, request_id: str, route: str, message: str) -> None:
        with self._lock:
            self.last_error = {"request_id": request_id, "route": route, "message": message[:300],
                               "at_unix": round(time.time())}

    @staticmethod
    def _pct(values: list[float], q: float) -> float | None:
        if not values:
            return None
        s = sorted(values)
        return round(s[min(len(s) - 1, int(q * len(s)))] * 1000, 1)

    def snapshot(self) -> dict:
        with self._lock:
            routes = sorted(self.requests)
            per = {r: {"requests": self.requests[r], "server_errors": self.errors[r], "rejected": self.rejected[r],
                       "p50_ms": self._pct(list(self.latency[r]), 0.5),
                       "p95_ms": self._pct(list(self.latency[r]), 0.95)} for r in routes}
            total = sum(self.requests.values())
            errs = sum(self.errors.values())
            return {"uptime_seconds": round(time.time() - STARTED), "requests": total, "server_errors": errs,
                    "error_rate": round(errs / total, 4) if total else 0.0, "routes": per,
                    "last_error": self.last_error}


class RateLimiter:
    """Sliding one-minute window per client IP, so one visitor can't swamp the free server."""

    def __init__(self, per_minute: int):
        self.per_minute = per_minute
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.time()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= self.per_minute:
                return False
            q.append(now)
            return True
