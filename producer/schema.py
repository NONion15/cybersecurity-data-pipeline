"""
Shared schema constants and event-creation helpers.

This module is the single source of truth for event field values,
validation constants, and ID/timestamp generation used by the
producer, consumer, API, and tests.

Schema version: 1.0
"""

import uuid
import random
from datetime import datetime, timezone
from typing import Optional


# ============================================================
# SCHEMA VERSION
# ============================================================

SCHEMA_VERSION = "1.0"


# ============================================================
# ALLOWED VALUES
# ============================================================

VALID_EVENT_TYPES = [
    "login_success",
    "login_failure",
    "network_activity",
    "server_error",
    "suspicious_behavior",
]

VALID_SEVERITIES = ["info", "warning", "high", "critical"]

VALID_SOURCES = [
    "auth-service",
    "web-app",
    "vpn-gateway",
    "server-monitor",
    "network-sensor",
]


# ============================================================
# SYNTHETIC DATA POOLS
# ============================================================

SYNTHETIC_USERS = [
    "alex.chen@sec.internal",
    "sarah.connor@corp.net",
    "root_admin",
    "service_account_db",
    "dev_deployer_01",
    "marcus.vance@fin.org",
    "elena.rostova@ops.io",
    "guest_user_882",
    "system_kernel",
    "vpn_user_east_04"
]

SYNTHETIC_DEVICES = [
    "SIEM-CORE-NODE-01",
    "FW-DMZ-PRIMARY",
    "EP-WRKSTN-CORP-409",
    "K8S-PROD-CLUSTER-A",
    "VPN-GATEWAY-EU-CENTRAL",
    "DB-CLUSTER-PRIMARY-01",
    "AUTH-OAUTH2-SVC-NODE2",
    "AWS-INGRESS-LB-09"
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def generate_event_id() -> str:
    """Generate a globally unique event ID (UUID4).

    Unlike the original sequential EVT-000001 format, UUIDs are
    unique across restarts and across multiple producer instances.
    """
    return str(uuid.uuid4())


def generate_timestamp() -> str:
    """Generate an ISO-8601 UTC timestamp ending with 'Z'.

    Example: '2026-08-12T10:00:00Z'
    """
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def generate_synthetic_ip() -> str:
    """Generate a synthetic private IPv4 address in 192.168.1.x range."""
    return f"192.168.1.{random.randint(1, 254)}"


# ============================================================
# EVENT FACTORY
# ============================================================

def create_event(
    event_type: str,
    severity: str,
    source: str,
    message: str,
    ip_address: str,
    user_id: Optional[str] = None,
    device_id: Optional[str] = None,
) -> dict:
    """Create a complete security event dictionary following schema v1.0.

    Args:
        event_type: One of VALID_EVENT_TYPES.
        severity:   One of VALID_SEVERITIES.
        source:     One of VALID_SOURCES.
        message:    Human-readable event description.
        ip_address: Synthetic IPv4 address.
        user_id:    Synthetic user ID or None.
        device_id:  Synthetic device ID (random if None).

    Returns:
        A dictionary with all 10 required event fields.
    """
    return {
        "event_id": generate_event_id(),
        "timestamp": generate_timestamp(),
        "event_type": event_type,
        "severity": severity,
        "source": source,
        "user_id": user_id,
        "ip_address": ip_address,
        "device_id": device_id or random.choice(SYNTHETIC_DEVICES),
        "message": message,
        "schema_version": SCHEMA_VERSION,
    }
