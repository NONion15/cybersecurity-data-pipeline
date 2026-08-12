"""
Event generation logic for different simulation modes.

Modes:
    normal        — Random mix of all event types (realistic traffic).
    brute-force   — Rapid login_failure events from one IP to trigger
                    the brute-force detection rule.
    server-errors — Repeated critical server_error events from one
                    source to trigger the repeated-critical-errors rule.
"""

import random
import logging
from typing import Optional

from producer.schema import (
    VALID_EVENT_TYPES,
    SYNTHETIC_USERS,
    SYNTHETIC_DEVICES,
    create_event,
    generate_synthetic_ip,
)


logger = logging.getLogger(__name__)


# ============================================================
# SEVERITY MAPPING
# ============================================================
# Maps each event type to the severity values it may produce.

SEVERITY_MAP: dict[str, list[str]] = {
    "login_success":      ["info"],
    "login_failure":      ["warning", "high"],
    "network_activity":   ["info", "warning"],
    "server_error":       ["warning", "high", "critical"],
    "suspicious_behavior": ["high", "critical"],
}


# ============================================================
# MESSAGE TEMPLATES
# ============================================================

MESSAGE_MAP: dict[str, str] = {
    "login_success":      "Successful user login",
    "login_failure":      "Failed user login attempt",
    "network_activity":   "Network activity detected",
    "server_error":       "Server error detected",
    "suspicious_behavior": "Suspicious behavior detected",
}


# ============================================================
# SOURCE MAPPING
# ============================================================
# Which sources are realistic for each event type.

SOURCE_MAP: dict[str, list[str]] = {
    "login_success":      ["auth-service", "web-app", "vpn-gateway"],
    "login_failure":      ["auth-service", "web-app", "vpn-gateway"],
    "network_activity":   ["network-sensor", "vpn-gateway"],
    "server_error":       ["web-app", "server-monitor"],
    "suspicious_behavior": ["network-sensor", "server-monitor", "auth-service"],
}


# ============================================================
# NORMAL MODE
# ============================================================

def generate_normal_event() -> dict:
    """Generate a single random security event with realistic field values."""

    event_type = random.choice(VALID_EVENT_TYPES)
    severity = random.choice(SEVERITY_MAP[event_type])
    source = random.choice(SOURCE_MAP[event_type])

    # Login events get a user_id; others may not.
    user_id: Optional[str] = None
    if event_type in ("login_success", "login_failure"):
        user_id = random.choice(SYNTHETIC_USERS)

    return create_event(
        event_type=event_type,
        severity=severity,
        source=source,
        message=MESSAGE_MAP[event_type],
        ip_address=generate_synthetic_ip(),
        user_id=user_id,
        device_id=random.choice(SYNTHETIC_DEVICES),
    )


# ============================================================
# BRUTE-FORCE MODE
# ============================================================

def generate_brute_force_event(target_ip: str) -> dict:
    """Generate a login_failure event from a fixed IP.

    The brute-force detection rule triggers when 5+ login_failure
    events arrive from the same IP within 60 seconds.

    Args:
        target_ip: The synthetic IP to use for every event.
    """
    return create_event(
        event_type="login_failure",
        severity=random.choice(["warning", "high"]),
        source="auth-service",
        message=f"Failed login attempt from {target_ip}",
        ip_address=target_ip,
        user_id=random.choice(SYNTHETIC_USERS),
        device_id=random.choice(SYNTHETIC_DEVICES),
    )


# ============================================================
# SERVER-ERRORS MODE
# ============================================================

def generate_server_error_event(
    target_source: str = "web-app",
) -> dict:
    """Generate a critical server_error event from a fixed source.

    The repeated-critical-errors rule triggers when 3+ critical
    server_error events arrive from the same source within 5 minutes.

    Args:
        target_source: The source system to attribute errors to.
    """
    return create_event(
        event_type="server_error",
        severity="critical",
        source=target_source,
        message=f"Critical server error on {target_source}",
        ip_address=generate_synthetic_ip(),
        device_id=random.choice(SYNTHETIC_DEVICES),
    )
