"""Privacy-conscious request telemetry for the single-process deployment baseline."""
from __future__ import annotations

import json
import logging
import re
import time
from collections import Counter
from threading import Lock
from uuid import UUID

logger = logging.getLogger("documind.access")


def configure_logging() -> None:
    """Emit structured logs to stdout; let the container platform collect them."""
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def _safe_route(scope: dict) -> str:
    route = scope.get("route")
    template = getattr(route, "path", None)
    if template:
        return str(template)[:160]
    path = scope.get("path", "/")
    path = re.sub(r"/[0-9a-fA-F-]{16,}(?=/|$)", "/{id}", path)
    path = re.sub(r"/\d+(?=/|$)", "/{id}", path)
    return path[:160]


class RequestMetrics:
    """Low-cardinality process-local counters; use Prometheus/OTel for replicas."""
    def __init__(self) -> None:
        self._lock = Lock()
        self._requests: Counter[tuple[str, str, str]] = Counter()
        self._duration_sum: Counter[tuple[str, str]] = Counter()

    def observe(self, method: str, route: str, status: int, duration: float) -> None:
        status_group = f"{status // 100}xx"
        key = (method, route, status_group)
        with self._lock:
            self._requests[key] += 1
            self._duration_sum[(method, route)] += duration

    def prometheus(self) -> str:
        with self._lock:
            requests = list(self._requests.items())
            durations = list(self._duration_sum.items())
        lines = [
            "# HELP documind_http_requests_total Completed HTTP requests.",
            "# TYPE documind_http_requests_total counter",
        ]
        for (method, route, status), count in requests:
            labels = f'method="{method}",route="{route}",status_group="{status}"'
            lines.append(f"documind_http_requests_total{{{labels}}} {count}")
        lines += [
            "# HELP documind_http_request_duration_seconds_sum Sum of completed request durations.",
            "# TYPE documind_http_request_duration_seconds_sum counter",
        ]
        for (method, route), total in durations:
            lines.append(f'documind_http_request_duration_seconds_sum{{method="{method}",route="{route}"}} {total:.6f}')
        return "\n".join(lines) + "\n"


metrics = RequestMetrics()


class ObservabilityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        started = time.perf_counter()
        status_code = 500
        async def wrapped_send(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
            await send(message)
        try:
            await self.app(scope, receive, wrapped_send)
        except Exception:
            duration = time.perf_counter() - started
            route = _safe_route(scope)
            logger.exception(json.dumps({
                "event": "http_request_exception", "method": scope.get("method", ""),
                "route": route, "status": 500, "duration_ms": round(duration * 1000, 2),
            }, separators=(",", ":")))
            metrics.observe(scope.get("method", ""), route, 500, duration)
            raise
        duration = time.perf_counter() - started
        route = _safe_route(scope)
        metrics.observe(scope.get("method", ""), route, status_code, duration)
        logger.info(json.dumps({
            "event": "http_request", "method": scope.get("method", ""),
            "route": route, "status": status_code,
            "duration_ms": round(duration * 1000, 2),
        }, separators=(",", ":")))
