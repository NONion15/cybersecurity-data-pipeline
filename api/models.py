"""
Pydantic response models for the Backend API.

These models define the shape of every API response, ensuring
consistent JSON output and automatic OpenAPI documentation.
"""

from typing import Optional
from pydantic import BaseModel


# ============================================================
# EVENT MODELS
# ============================================================

class EventResponse(BaseModel):
    """A single security event as returned by the API."""
    event_id: str
    timestamp: str
    event_type: str
    severity: str
    source: str
    user_id: Optional[str] = None
    ip_address: str
    device_id: str
    message: str
    schema_version: str = "1.0"


# ============================================================
# ALERT MODELS
# ============================================================

class AlertResponse(BaseModel):
    """A single threat alert as returned by the API."""
    alert_id: str
    alert_type: str
    severity: str
    detected_at: str
    related_ip_address: Optional[str] = None
    related_device_id: Optional[str] = None
    event_count: int
    time_window_seconds: int
    rule_name: str
    message: str


# ============================================================
# METRICS MODEL
# ============================================================

class MetricsResponse(BaseModel):
    """Aggregate pipeline metrics."""
    status: str = "ok"
    events_received: int = 0
    events_valid: int = 0
    events_quarantined: int = 0
    malformed_json: int = 0
    alerts_created: int = 0
    storage_writes: int = 0
    storage_failures: int = 0
    storage_mode: str = "unknown"
    failed_login_count: int = 0
    critical_alert_count: int = 0
    suspicious_ip_count: int = 0


# ============================================================
# HEALTH MODEL
# ============================================================

class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    storage_mode: str
    storage_available: bool
    events_stored: int = 0
    alerts_stored: int = 0
    quarantine_stored: int = 0
    message: str = ""


# ============================================================
# SUSPICIOUS IP MODEL
# ============================================================

class SuspiciousIPResponse(BaseModel):
    """A suspicious IP with its event/alert counts."""
    ip_address: str
    failed_login_count: int = 0
    alert_count: int = 0
    last_seen: Optional[str] = None


# ============================================================
# DEMO CONTROL MODEL
# ============================================================

class DemoControlResponse(BaseModel):
    """Response from demo control endpoints."""
    status: str
    message: str
    mode: str = ""
