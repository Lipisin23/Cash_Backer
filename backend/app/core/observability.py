from __future__ import annotations

import json
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Gauge, Histogram

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests processed",
    ["method", "handler", "status"],
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "handler"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently in progress",
    ["method"],
)
HTTP_ERRORS_TOTAL = Counter(
    "http_errors_total",
    "Total number of HTTP 5xx and unhandled errors",
    ["method", "handler", "status"],
)
DB_UP = Gauge(
    "cashbacker_db_up",
    "Database connectivity status from health check (1 = up, 0 = down)",
)
RECOMMENDATIONS_TOTAL = Counter(
    "cashbacker_recommendations_total",
    "Total cashback recommendation calculations",
    ["category", "scope", "status"],
)
RECOMMENDATION_AMOUNT_RUB = Histogram(
    "cashbacker_recommendation_amount_rub",
    "Purchase amount in RUB submitted to recommendation calculations",
    buckets=(100, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000),
)
AUTH_EVENTS_TOTAL = Counter(
    "cashbacker_auth_events_total",
    "Authentication lifecycle events",
    ["action", "outcome"],
)

_EXTRA_FIELDS = (
    "method",
    "path",
    "route",
    "status_code",
    "duration_ms",
    "client_ip",
    "category",
    "scope",
    "action",
    "outcome",
)


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON enriched with correlation request_id."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None) or request_id_ctx.get(),
        }
        for field in _EXTRA_FIELDS:
            val = getattr(record, field, None)
            if val is not None:
                payload[field] = val
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: int = logging.INFO) -> None:
    """Configures root and uvicorn loggers to emit structured JSON to stdout."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    for name in ("uvicorn", "uvicorn.error"):
        uv_logger = logging.getLogger(name)
        uv_logger.handlers.clear()
        uv_logger.propagate = True
        uv_logger.setLevel(level)


def sanitize_request_id(raw: str | None) -> str:
    """Accepts a safe caller-provided X-Request-ID or generates a new UUID hex."""
    if raw:
        candidate = raw.strip()
        if _REQUEST_ID_RE.match(candidate):
            return candidate
    return uuid.uuid4().hex


def resolve_handler(request: Request) -> str:
    """Returns the matched FastAPI route template to avoid unbounded label cardinality."""
    route = request.scope.get("route")
    route_path = getattr(route, "path", None)
    if route_path:
        return str(route_path)
    if request.url.path in ("/health", "/metrics"):
        return request.url.path
    return "unmatched"


def _extract_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "-"


async def observability_middleware(request: Request, call_next) -> Response:
    """Attaches X-Request-ID, records Prometheus HTTP metrics, and logs structured JSON."""
    req_id = sanitize_request_id(request.headers.get("x-request-id"))
    token = request_id_ctx.set(req_id)
    request.state.request_id = req_id

    path = request.url.path
    method = request.method
    is_metrics_scrape = path == "/metrics"
    start = time.perf_counter()
    status_code = 500
    response: Response | None = None

    logger = logging.getLogger("cashbacker.http")
    if not is_metrics_scrape:
        HTTP_REQUESTS_IN_PROGRESS.labels(method=method).inc()

    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception:
        logger.exception(
            "unhandled_request_error",
            extra={
                "method": method,
                "path": path,
                "route": resolve_handler(request),
                "status_code": 500,
                "duration_ms": round((time.perf_counter() - start) * 1000, 2),
                "client_ip": _extract_client_ip(request),
            },
        )
        response = JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "request_id": req_id},
        )
    finally:
        duration_sec = time.perf_counter() - start
        duration_ms = round(duration_sec * 1000, 2)
        handler = resolve_handler(request)

        if not is_metrics_scrape:
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method).dec()
            status_str = str(status_code)
            HTTP_REQUESTS_TOTAL.labels(method=method, handler=handler, status=status_str).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(method=method, handler=handler).observe(duration_sec)
            if status_code >= 500:
                HTTP_ERRORS_TOTAL.labels(method=method, handler=handler, status=status_str).inc()

            log_extra = {
                "method": method,
                "path": path,
                "route": handler,
                "status_code": status_code,
                "duration_ms": duration_ms,
                "client_ip": _extract_client_ip(request),
            }
            if status_code >= 500:
                logger.error("http_request", extra=log_extra)
            elif status_code >= 400:
                logger.warning("http_request", extra=log_extra)
            elif path != "/health":
                logger.info("http_request", extra=log_extra)

        request_id_ctx.reset(token)

    response.headers["X-Request-ID"] = req_id
    return response
