"""
Backend API for the Cyber Threat Intelligence Pipeline.

Serves events, alerts, and metrics to the dashboard over HTTP.
Never exposes Kafka, HDFS credentials, or internal infrastructure details.

Usage:
    python -m api.main
    # or:
    uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

Endpoints:
    GET  /health              — Pipeline and storage health
    GET  /api/events          — Recent events (limit, event_type, severity filters)
    GET  /api/alerts          — Recent alerts
    GET  /api/metrics         — Aggregate pipeline metrics
    GET  /api/top-suspicious-ips — IPs with most suspicious activity
    POST /api/demo/normal-traffic  — Start normal event generation info
    POST /api/demo/brute-force     — Start brute-force simulation info
"""

import os
import logging
from datetime import datetime, timezone
from collections import Counter
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from consumer.storage import create_storage
from api.models import (
    EventResponse,
    AlertResponse,
    MetricsResponse,
    HealthResponse,
    SuspiciousIPResponse,
    DemoControlResponse,
)

# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger("api")


# ============================================================
# APP SETUP
# ============================================================

app = FastAPI(
    title="Cyber Threat Intelligence Pipeline API",
    description=(
        "Read-only API serving events, alerts, and metrics from the "
        "cybersecurity data pipeline. All data is synthetic."
    ),
    version="1.0.0",
)

# --- CORS ---
# Allow the Vercel-deployed dashboard and localhost dev servers.
cors_origins_str = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000"
)
cors_origins = [origin.strip() for origin in cors_origins_str.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# --- Storage ---
# Initialize once at startup. The storage backend reads from the same
# data directory that the consumer writes to.
storage = create_storage()
logger.info("API storage mode: %s", storage.mode_name)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def _today() -> str:
    """Return today's date as YYYY-MM-DD in UTC."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ============================================================
# GET /health
# ============================================================

@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check():
    """Check pipeline and storage health.

    Reports storage mode, availability, and data counts.
    Never exposes credentials or internal paths.
    """
    try:
        events = storage.read_events(None, None, 1)
        alerts = storage.read_alerts(None, 1)
        quarantine = storage.read_quarantine(None, 1)

        events_count = len(storage.read_events(None, None, 10000))
        alerts_count = len(storage.read_alerts(None, 10000))
        quarantine_count = len(storage.read_quarantine(None, 10000))

        return HealthResponse(
            status="ok",
            storage_mode=storage.mode_name,
            storage_available=True,
            events_stored=events_count,
            alerts_stored=alerts_count,
            quarantine_stored=quarantine_count,
            message="Pipeline is operational",
        )

    except Exception as exc:
        logger.error("Health check failed: %s", exc)
        return HealthResponse(
            status="degraded",
            storage_mode=storage.mode_name,
            storage_available=False,
            message=f"Storage check failed: {type(exc).__name__}",
        )


# ============================================================
# GET /api/events
# ============================================================

@app.get("/api/events", response_model=list[EventResponse], tags=["Events"])
def get_events(
    limit: int = Query(default=100, ge=1, le=1000, description="Max events to return"),
    event_type: Optional[str] = Query(default=None, description="Filter by event type"),
    severity: Optional[str] = Query(default=None, description="Filter by severity"),
    event_date: Optional[str] = Query(default=None, description="Filter by date (YYYY-MM-DD)"),
):
    """Return recent events from storage.

    Supports optional filtering by event_type, severity, and date.
    Returns events in storage order (most recent batches first).
    """
    try:
        raw_events = storage.read_events(event_date, event_type, limit * 2)

        # Apply severity filter in-memory (storage doesn't partition by severity).
        if severity:
            raw_events = [e for e in raw_events if e.get("severity") == severity]

        # Limit results.
        raw_events = raw_events[:limit]

        return [EventResponse(**e) for e in raw_events]

    except Exception as exc:
        logger.error("Failed to read events: %s", exc)
        return []


# ============================================================
# GET /api/alerts
# ============================================================

@app.get("/api/alerts", response_model=list[AlertResponse], tags=["Alerts"])
def get_alerts(
    limit: int = Query(default=50, ge=1, le=500, description="Max alerts to return"),
    event_date: Optional[str] = Query(default=None, description="Filter by date"),
):
    """Return recent alerts from storage."""
    try:
        raw_alerts = storage.read_alerts(event_date, limit)
        return [AlertResponse(**a) for a in raw_alerts]

    except Exception as exc:
        logger.error("Failed to read alerts: %s", exc)
        return []


# ============================================================
# GET /api/metrics
# ============================================================

@app.get("/api/metrics", response_model=MetricsResponse, tags=["Metrics"])
def get_metrics():
    """Return aggregate pipeline metrics computed from stored data.

    Counts events, alerts, and quarantine records currently in storage.
    This is a read-time computation, not a live counter from the consumer.
    """
    try:
        all_events = storage.read_events(None, None, 50000)
        all_alerts = storage.read_alerts(None, 50000)
        all_quarantine = storage.read_quarantine(None, 50000)

        # Count failed logins.
        failed_logins = sum(
            1 for e in all_events if e.get("event_type") == "login_failure"
        )

        # Count critical alerts.
        critical_alerts = sum(
            1 for a in all_alerts if a.get("severity") == "critical"
        )

        # Count suspicious IPs (IPs involved in alerts).
        suspicious_ips = set()
        for a in all_alerts:
            ip = a.get("related_ip_address")
            if ip:
                suspicious_ips.add(ip)

        return MetricsResponse(
            status="ok",
            events_received=len(all_events) + len(all_quarantine),
            events_valid=len(all_events),
            events_quarantined=len(all_quarantine),
            malformed_json=sum(
                1 for q in all_quarantine if q.get("error_code") == "MALFORMED_JSON"
            ),
            alerts_created=len(all_alerts),
            storage_writes=0,  # Not tracked at API level.
            storage_failures=0,
            storage_mode=storage.mode_name,
            failed_login_count=failed_logins,
            critical_alert_count=critical_alerts,
            suspicious_ip_count=len(suspicious_ips),
        )

    except Exception as exc:
        logger.error("Failed to compute metrics: %s", exc)
        return MetricsResponse(status="error", storage_mode=storage.mode_name)


# ============================================================
# GET /api/top-suspicious-ips
# ============================================================

@app.get(
    "/api/top-suspicious-ips",
    response_model=list[SuspiciousIPResponse],
    tags=["Metrics"],
)
def get_top_suspicious_ips(
    limit: int = Query(default=10, ge=1, le=100, description="Max IPs to return"),
):
    """Return IPs with the most suspicious activity.

    Ranks IPs by failed login count from stored events.
    """
    try:
        all_events = storage.read_events(None, None, 50000)
        all_alerts = storage.read_alerts(None, 50000)

        # Count failed logins per IP.
        failed_counter: Counter = Counter()
        last_seen: dict[str, str] = {}
        for e in all_events:
            if e.get("event_type") == "login_failure":
                ip = e.get("ip_address", "")
                if ip:
                    failed_counter[ip] += 1
                    ts = e.get("timestamp", "")
                    if ts > last_seen.get(ip, ""):
                        last_seen[ip] = ts

        # Count alerts per IP.
        alert_counter: Counter = Counter()
        for a in all_alerts:
            ip = a.get("related_ip_address")
            if ip:
                alert_counter[ip] += 1

        # Merge and rank.
        all_ips = set(failed_counter.keys()) | set(alert_counter.keys())
        results = []
        for ip in all_ips:
            results.append(
                SuspiciousIPResponse(
                    ip_address=ip,
                    failed_login_count=failed_counter.get(ip, 0),
                    alert_count=alert_counter.get(ip, 0),
                    last_seen=last_seen.get(ip),
                )
            )

        # Sort by failed logins descending, then alert count.
        results.sort(
            key=lambda r: (r.failed_login_count, r.alert_count),
            reverse=True,
        )

        return results[:limit]

    except Exception as exc:
        logger.error("Failed to compute suspicious IPs: %s", exc)
        return []


# ============================================================
# POST /api/demo/normal-traffic
# ============================================================

@app.post("/api/demo/normal-traffic", response_model=DemoControlResponse, tags=["Demo"])
def demo_normal_traffic():
    """Provide instructions for starting normal traffic generation.

    This endpoint does NOT directly start a producer process.
    It returns the command to run the producer from a terminal.
    The browser never gets direct access to Kafka.
    """
    return DemoControlResponse(
        status="info",
        mode="normal",
        message=(
            "To start normal traffic generation, run in a terminal:\n"
            "  python -m producer.producer --mode normal --rate 2\n\n"
            "The producer will send synthetic events to Kafka. "
            "The consumer will validate and store them. "
            "Refresh the dashboard to see results."
        ),
    )


# ============================================================
# POST /api/demo/brute-force
# ============================================================

@app.post("/api/demo/brute-force", response_model=DemoControlResponse, tags=["Demo"])
def demo_brute_force():
    """Provide instructions for starting brute-force simulation.

    This endpoint does NOT directly start a producer process.
    It returns the command to run the producer from a terminal.
    """
    return DemoControlResponse(
        status="info",
        mode="brute-force",
        message=(
            "To simulate a brute-force attack, run in a terminal:\n"
            "  python -m producer.producer --mode brute-force --rate 5\n\n"
            "This will generate rapid login_failure events from a single IP. "
            "The detection engine will trigger a brute_force alert after "
            "5 failures within 60 seconds. Watch the alerts panel on the dashboard."
        ),
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    import uvicorn

    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))

    logger.info("Starting API server on %s:%d", host, port)
    uvicorn.run(
        "api.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info",
    )
