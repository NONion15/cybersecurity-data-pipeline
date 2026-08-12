"""
Rule-based threat detection engine.

Implements three deterministic, explainable detection rules:

1. Brute-force login detection
   Trigger: ≥ THRESHOLD login_failure events from the same IP within WINDOW seconds.
   Default: 5 failures in 60 seconds.

2. Repeated critical server errors
   Trigger: ≥ THRESHOLD critical server_error events from the same source within WINDOW seconds.
   Default: 3 critical errors in 300 seconds (5 minutes).

3. Unusual event rate
   Trigger: ≥ THRESHOLD events from the same device_id within WINDOW seconds.
   Default: 20 events in 30 seconds.

All thresholds are configurable via environment variables.
No machine learning is used — all detection is rule-based and explainable.

Usage:
    engine = DetectionEngine()
    alerts = engine.process_event(event)  # returns list of alerts (0 or 1)
"""

import os
import uuid
import logging
from datetime import datetime, timezone
from collections import defaultdict
from typing import Optional

logger = logging.getLogger("detectors.rules")


# ============================================================
# CONFIGURATION (from environment or defaults)
# ============================================================

BRUTE_FORCE_THRESHOLD = int(os.getenv("BRUTE_FORCE_THRESHOLD", "5"))
BRUTE_FORCE_WINDOW = int(os.getenv("BRUTE_FORCE_WINDOW", "60"))

CRITICAL_ERROR_THRESHOLD = int(os.getenv("CRITICAL_ERROR_THRESHOLD", "3"))
CRITICAL_ERROR_WINDOW = int(os.getenv("CRITICAL_ERROR_WINDOW", "300"))

EVENT_RATE_THRESHOLD = int(os.getenv("EVENT_RATE_THRESHOLD", "20"))
EVENT_RATE_WINDOW = int(os.getenv("EVENT_RATE_WINDOW", "30"))


# ============================================================
# HELPERS
# ============================================================

def _generate_alert_id() -> str:
    """Generate a unique alert ID."""
    return f"alert-{uuid.uuid4()}"


def _now_iso() -> str:
    """Generate an ISO-8601 UTC timestamp ending with 'Z'."""
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def _parse_timestamp(ts_str: str) -> float:
    """Parse an ISO-8601 UTC timestamp string to epoch seconds.

    Handles both '...Z' and '...+00:00' formats.
    Returns 0.0 on parse failure (event will still be processed,
    just won't participate in time-window calculations correctly).
    """
    try:
        cleaned = ts_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        return dt.timestamp()
    except (ValueError, AttributeError):
        return 0.0


def _prune_window(timestamps: list[float], now: float, window: int) -> list[float]:
    """Remove timestamps older than (now - window) seconds.

    Returns the pruned list. Modifies in place for efficiency.
    """
    cutoff = now - window
    # Find the first timestamp that is within the window.
    # Timestamps are appended in order, so we can scan from the front.
    i = 0
    while i < len(timestamps) and timestamps[i] < cutoff:
        i += 1
    if i > 0:
        del timestamps[:i]
    return timestamps


# ============================================================
# ALERT FACTORY
# ============================================================

def create_alert(
    alert_type: str,
    severity: str,
    rule_name: str,
    message: str,
    event_count: int,
    time_window_seconds: int,
    related_ip_address: Optional[str] = None,
    related_device_id: Optional[str] = None,
) -> dict:
    """Create a complete alert dictionary following the alert schema.

    Args:
        alert_type:          One of brute_force, repeated_critical_errors, unusual_event_rate.
        severity:            One of warning, high, critical.
        rule_name:           Human-readable rule name.
        message:             Human-readable explanation.
        event_count:         Number of triggering events.
        time_window_seconds: The detection window in seconds.
        related_ip_address:  The IP address involved, or None.
        related_device_id:   The device ID involved, or None.

    Returns:
        A dictionary with all required alert fields.
    """
    return {
        "alert_id": _generate_alert_id(),
        "alert_type": alert_type,
        "severity": severity,
        "detected_at": _now_iso(),
        "related_ip_address": related_ip_address,
        "related_device_id": related_device_id,
        "event_count": event_count,
        "time_window_seconds": time_window_seconds,
        "rule_name": rule_name,
        "message": message,
    }


# ============================================================
# DETECTION ENGINE
# ============================================================

class DetectionEngine:
    """Stateful rule-based detection engine.

    Maintains sliding time-window state for each rule.
    Call `process_event(event)` for every validated event;
    it returns a list of alerts (usually 0 or 1).

    Example:
        engine = DetectionEngine()
        for event in stream:
            alerts = engine.process_event(event)
            for alert in alerts:
                store_alert(alert)
    """

    def __init__(
        self,
        brute_force_threshold: int = BRUTE_FORCE_THRESHOLD,
        brute_force_window: int = BRUTE_FORCE_WINDOW,
        critical_error_threshold: int = CRITICAL_ERROR_THRESHOLD,
        critical_error_window: int = CRITICAL_ERROR_WINDOW,
        event_rate_threshold: int = EVENT_RATE_THRESHOLD,
        event_rate_window: int = EVENT_RATE_WINDOW,
    ):
        # Configurable thresholds.
        self.brute_force_threshold = brute_force_threshold
        self.brute_force_window = brute_force_window
        self.critical_error_threshold = critical_error_threshold
        self.critical_error_window = critical_error_window
        self.event_rate_threshold = event_rate_threshold
        self.event_rate_window = event_rate_window

        # --- Rule 1: Brute-force state ---
        # Maps ip_address → list of epoch timestamps of login_failure events.
        self._brute_force_timestamps: dict[str, list[float]] = defaultdict(list)
        # Maps ip_address → True if an alert was already fired in the current window.
        # Resets when the window clears (no events in the window for that IP).
        self._brute_force_alerted: dict[str, bool] = defaultdict(bool)

        # --- Rule 2: Repeated critical errors state ---
        # Maps source → list of epoch timestamps of critical server_error events.
        self._critical_error_timestamps: dict[str, list[float]] = defaultdict(list)
        self._critical_error_alerted: dict[str, bool] = defaultdict(bool)

        # --- Rule 3: Unusual event rate state ---
        # Maps device_id → list of epoch timestamps of all events.
        self._event_rate_timestamps: dict[str, list[float]] = defaultdict(list)
        self._event_rate_alerted: dict[str, bool] = defaultdict(bool)

        # Total alerts generated (for metrics).
        self.total_alerts = 0

    def process_event(self, event: dict) -> list[dict]:
        """Process a single validated event through all detection rules.

        Args:
            event: A validated event dictionary.

        Returns:
            A list of alert dictionaries (empty if no rules triggered).
        """
        alerts: list[dict] = []

        event_ts = _parse_timestamp(event.get("timestamp", ""))
        event_type = event.get("event_type", "")
        severity = event.get("severity", "")
        ip_address = event.get("ip_address", "")
        device_id = event.get("device_id", "")
        source = event.get("source", "")

        # --- Rule 1: Brute-force login detection ---
        if event_type == "login_failure" and ip_address:
            alert = self._check_brute_force(ip_address, event_ts)
            if alert:
                alerts.append(alert)

        # --- Rule 2: Repeated critical server errors ---
        if event_type == "server_error" and severity == "critical" and source:
            alert = self._check_critical_errors(source, event_ts)
            if alert:
                alerts.append(alert)

        # --- Rule 3: Unusual event rate ---
        if device_id:
            alert = self._check_event_rate(device_id, event_ts)
            if alert:
                alerts.append(alert)

        self.total_alerts += len(alerts)
        return alerts

    # --------------------------------------------------------
    # Rule 1: Brute-force login detection
    # --------------------------------------------------------

    def _check_brute_force(self, ip_address: str, event_ts: float) -> Optional[dict]:
        """Check if this login_failure triggers a brute-force alert.

        Fires once per IP per active window. Resets when the window
        clears (all old timestamps pruned out).
        """
        timestamps = self._brute_force_timestamps[ip_address]
        timestamps.append(event_ts)
        _prune_window(timestamps, event_ts, self.brute_force_window)

        # If the window cleared completely and we had alerted before, reset.
        if len(timestamps) == 1:
            self._brute_force_alerted[ip_address] = False

        # Check threshold — only fire once per window.
        if (
            len(timestamps) >= self.brute_force_threshold
            and not self._brute_force_alerted[ip_address]
        ):
            self._brute_force_alerted[ip_address] = True
            alert = create_alert(
                alert_type="brute_force",
                severity="critical",
                rule_name="Brute-Force Login Detection",
                message=(
                    f"Possible brute-force login attack: {len(timestamps)} failed "
                    f"login attempts from IP {ip_address} within "
                    f"{self.brute_force_window} seconds"
                ),
                event_count=len(timestamps),
                time_window_seconds=self.brute_force_window,
                related_ip_address=ip_address,
            )
            logger.warning(
                "ALERT [brute_force] IP=%s, failures=%d in %ds",
                ip_address, len(timestamps), self.brute_force_window,
            )
            return alert

        return None

    # --------------------------------------------------------
    # Rule 2: Repeated critical server errors
    # --------------------------------------------------------

    def _check_critical_errors(self, source: str, event_ts: float) -> Optional[dict]:
        """Check if this critical server_error triggers a repeated-errors alert."""
        timestamps = self._critical_error_timestamps[source]
        timestamps.append(event_ts)
        _prune_window(timestamps, event_ts, self.critical_error_window)

        if len(timestamps) == 1:
            self._critical_error_alerted[source] = False

        if (
            len(timestamps) >= self.critical_error_threshold
            and not self._critical_error_alerted[source]
        ):
            self._critical_error_alerted[source] = True
            alert = create_alert(
                alert_type="repeated_critical_errors",
                severity="high",
                rule_name="Repeated Critical Server Errors",
                message=(
                    f"Repeated critical server errors: {len(timestamps)} critical "
                    f"errors from source '{source}' within "
                    f"{self.critical_error_window} seconds"
                ),
                event_count=len(timestamps),
                time_window_seconds=self.critical_error_window,
                related_ip_address=None,
                related_device_id=None,
            )
            logger.warning(
                "ALERT [repeated_critical_errors] source=%s, errors=%d in %ds",
                source, len(timestamps), self.critical_error_window,
            )
            return alert

        return None

    # --------------------------------------------------------
    # Rule 3: Unusual event rate
    # --------------------------------------------------------

    def _check_event_rate(self, device_id: str, event_ts: float) -> Optional[dict]:
        """Check if this event triggers an unusual-rate alert for the device."""
        timestamps = self._event_rate_timestamps[device_id]
        timestamps.append(event_ts)
        _prune_window(timestamps, event_ts, self.event_rate_window)

        if len(timestamps) == 1:
            self._event_rate_alerted[device_id] = False

        if (
            len(timestamps) >= self.event_rate_threshold
            and not self._event_rate_alerted[device_id]
        ):
            self._event_rate_alerted[device_id] = True
            alert = create_alert(
                alert_type="unusual_event_rate",
                severity="warning",
                rule_name="Unusual Event Rate",
                message=(
                    f"Unusual event rate: {len(timestamps)} events from device "
                    f"'{device_id}' within {self.event_rate_window} seconds"
                ),
                event_count=len(timestamps),
                time_window_seconds=self.event_rate_window,
                related_device_id=device_id,
            )
            logger.warning(
                "ALERT [unusual_event_rate] device=%s, events=%d in %ds",
                device_id, len(timestamps), self.event_rate_window,
            )
            return alert

        return None

    def reset(self) -> None:
        """Clear all detection state. Useful for testing."""
        self._brute_force_timestamps.clear()
        self._brute_force_alerted.clear()
        self._critical_error_timestamps.clear()
        self._critical_error_alerted.clear()
        self._event_rate_timestamps.clear()
        self._event_rate_alerted.clear()
        self.total_alerts = 0
