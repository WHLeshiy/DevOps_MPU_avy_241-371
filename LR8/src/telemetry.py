"""One worker per container. Only server-defined fields enter HTTP logs."""

import json
import logging
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from fastapi import Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

requests = Counter("auction_requests", "HTTP responses", ["route", "method", "status"])
errors = Counter("auction_errors", "HTTP errors", ["kind"])
duration = Histogram("auction_duration_seconds", "HTTP latency", ["route"])
ready = Gauge("auction_ready", "Last health probe including PostgreSQL")
bids = Counter("auction_bids", "Bid requests", ["result"])
for outcome in ("accepted", "rejected", "failed"):
    bids.labels(outcome)
for kind in ("4xx", "5xx"):
    errors.labels(kind)


def metrics():
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


async def observe(request: Request, call_next):
    start = perf_counter()
    request_id = uuid4().hex
    code = 500
    try:
        response = await call_next(request)
        code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        route = getattr(request.scope.get("route"), "path", "unknown")
        method = request.method if request.method in {"POST", "GET", "HEAD", "OPTIONS"} else "OTHER"
        latency = perf_counter() - start
        event = "http_request"
        if route == "/health" and method == "GET":
            ready.set(int(code == 200))
            event = "database_unavailable" if code == 503 else "health_check"
        if route == "/api/lots/{lot_id}/bids" and method == "POST":
            event = "bid"
            bids.labels(
                "accepted" if code == 201 else "failed" if code >= 500 else "rejected"
            ).inc()
        if route != "/metrics":
            requests.labels(route, method, str(code)).inc()
            duration.labels(route).observe(latency)
            if code >= 400:
                errors.labels(f"{code // 100}xx").inc()
            print(
                json.dumps(
                    dict(
                        time=datetime.now(UTC).isoformat(),
                        level="ERROR" if code >= 500 else "WARNING" if code >= 400 else "INFO",
                        event=event,
                        route=route,
                        method=method,
                        status=code,
                        result="error" if code >= 400 else "ok",
                        request_id=request_id,
                        duration_ms=round(latency * 1000, 2),
                    )
                ),
                flush=True,
            )


class SafeServerLog(logging.Filter):
    """Suppress raw exception details and invalid request data in Uvicorn logs."""

    def filter(self, record):
        if record.exc_info or record.levelno >= logging.WARNING:
            record.msg = "Server event. Check structured HTTP logs."
            record.args = ()
            record.exc_info = record.exc_text = record.stack_info = None
        return True
