"""
Tests for the rule-based detection engine.

Run with:
    pytest tests/test_detectors.py -v
"""

import pytest

from detectors.rules import (
    DetectionEngine,
    create_alert,
    _parse_timestamp,
    _prune_window,
)


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def engine() -> DetectionEngine:
    """Create a detection engine with default thresholds."""
    return DetectionEngine()


def _make_event(
    event_type: str = "login_failure",
    severity: str = "warning",
    ip_address: str = "192.168.1.10",
    device_id: str = "DEV-001",
    source: str = "auth-service",
    timestamp: str = "2026-08-12T10:00:00Z",
) -> dict:
    """Create a minimal valid event for testing."""
    return {
        "event_id": "test-id",
        "timestamp": timestamp,
        "event_type": event_type,
        "severity": severity,
        "source": source,
        "user_id": "user_001",
        "ip_address": ip_address,
        "device_id": device_id,
        "message": "Test event",
        "schema_version": "1.0",
    }


def _make_timestamps(base: str, count: int, interval: int = 5) -> list[str]:
    """Generate a sequence of ISO timestamps starting at base, spaced by interval seconds."""
    base_epoch = _parse_timestamp(base)
    return [
        f"2026-08-12T{int(base_epoch + i * interval) // 3600 % 24:02d}:"
        f"{int(base_epoch + i * interval) // 60 % 60:02d}:"
        f"{int(base_epoch + i * interval) % 60:02d}Z"
        for i in range(count)
    ]


# ============================================================
# HELPER TESTS
# ============================================================

class TestHelpers:
    """Tests for utility functions."""

    def test_parse_timestamp_z_format(self):
        epoch = _parse_timestamp("2026-08-12T10:00:00Z")
        assert epoch > 0

    def test_parse_timestamp_invalid(self):
        epoch = _parse_timestamp("not-a-timestamp")
        assert epoch == 0.0

    def test_parse_timestamp_none(self):
        epoch = _parse_timestamp("")
        assert epoch == 0.0

    def test_prune_window_removes_old(self):
        timestamps = [100.0, 200.0, 300.0, 400.0, 500.0]
        result = _prune_window(timestamps, 500.0, 200)
        # Cutoff = 500 - 200 = 300. Events at 100, 200 are removed.
        assert result == [300.0, 400.0, 500.0]

    def test_prune_window_keeps_all(self):
        timestamps = [100.0, 200.0, 300.0]
        result = _prune_window(timestamps, 300.0, 300)
        assert result == [100.0, 200.0, 300.0]

    def test_create_alert_fields(self):
        alert = create_alert(
            alert_type="brute_force",
            severity="critical",
            rule_name="Test Rule",
            message="Test message",
            event_count=5,
            time_window_seconds=60,
            related_ip_address="192.168.1.10",
        )
        assert alert["alert_type"] == "brute_force"
        assert alert["severity"] == "critical"
        assert alert["rule_name"] == "Test Rule"
        assert alert["event_count"] == 5
        assert alert["time_window_seconds"] == 60
        assert alert["related_ip_address"] == "192.168.1.10"
        assert alert["related_device_id"] is None
        assert alert["alert_id"].startswith("alert-")
        assert alert["detected_at"].endswith("Z")
        assert alert["message"] == "Test message"


# ============================================================
# RULE 1: BRUTE-FORCE LOGIN DETECTION
# ============================================================

class TestBruteForceDetection:
    """Tests for brute-force login detection rule."""

    def test_exactly_at_threshold_triggers(self, engine):
        """5 login_failure from same IP within 60s → 1 alert."""
        base_ts = "2026-08-12T10:00:00Z"
        alerts_total = []

        for i in range(5):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        assert len(alerts_total) == 1
        alert = alerts_total[0]
        assert alert["alert_type"] == "brute_force"
        assert alert["severity"] == "critical"
        assert alert["related_ip_address"] == "192.168.1.10"
        assert alert["event_count"] == 5

    def test_below_threshold_no_alert(self, engine):
        """4 login_failure from same IP → no alert."""
        alerts_total = []

        for i in range(4):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        assert len(alerts_total) == 0

    def test_no_duplicate_alerts_same_window(self, engine):
        """6 login_failure from same IP → still only 1 alert (dedup)."""
        alerts_total = []

        for i in range(6):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        assert len(alerts_total) == 1

    def test_different_ips_independent(self, engine):
        """5 failures from IP-A and 5 from IP-B → 2 alerts."""
        alerts_total = []

        for ip in ["192.168.1.10", "192.168.1.20"]:
            for i in range(5):
                ts = f"2026-08-12T10:00:{i * 5:02d}Z"
                event = _make_event(
                    event_type="login_failure",
                    ip_address=ip,
                    timestamp=ts,
                )
                alerts = engine.process_event(event)
                alerts_total.extend(alerts)

        assert len(alerts_total) == 2

    def test_login_success_does_not_trigger(self, engine):
        """login_success events should not trigger brute-force rule."""
        alerts_total = []

        for i in range(10):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_success",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        # Filter only brute_force alerts (event rate might trigger)
        brute_force = [a for a in alerts_total if a["alert_type"] == "brute_force"]
        assert len(brute_force) == 0

    def test_events_outside_window_no_alert(self, engine):
        """5 failures spread over 2 minutes (outside 60s window) → no alert."""
        alerts_total = []

        for i in range(5):
            # 25 seconds apart = 100 seconds total span
            ts = f"2026-08-12T10:{i * 25 // 60:02d}:{i * 25 % 60:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        brute_force = [a for a in alerts_total if a["alert_type"] == "brute_force"]
        assert len(brute_force) == 0

    def test_custom_threshold(self):
        """Custom threshold of 3 should trigger on 3 failures."""
        engine = DetectionEngine(brute_force_threshold=3, brute_force_window=60)
        alerts_total = []

        for i in range(3):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        brute_force = [a for a in alerts_total if a["alert_type"] == "brute_force"]
        assert len(brute_force) == 1

    def test_normal_traffic_no_false_alert(self, engine):
        """A mix of normal events should not trigger brute-force."""
        alerts_total = []
        types = ["login_success", "network_activity", "login_failure",
                 "login_success", "network_activity"]

        for i, etype in enumerate(types):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type=etype,
                severity="info" if etype == "login_success" else "warning",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        brute_force = [a for a in alerts_total if a["alert_type"] == "brute_force"]
        assert len(brute_force) == 0


# ============================================================
# RULE 2: REPEATED CRITICAL SERVER ERRORS
# ============================================================

class TestCriticalErrorDetection:
    """Tests for repeated critical server error detection rule."""

    def test_three_critical_errors_triggers(self, engine):
        """3 critical server_error from same source → 1 alert."""
        alerts_total = []

        for i in range(3):
            ts = f"2026-08-12T10:00:{i * 10:02d}Z"
            event = _make_event(
                event_type="server_error",
                severity="critical",
                source="web-app",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        critical = [a for a in alerts_total if a["alert_type"] == "repeated_critical_errors"]
        assert len(critical) == 1
        assert critical[0]["severity"] == "high"

    def test_two_critical_errors_no_alert(self, engine):
        """2 critical server_error → no alert."""
        alerts_total = []

        for i in range(2):
            ts = f"2026-08-12T10:00:{i * 10:02d}Z"
            event = _make_event(
                event_type="server_error",
                severity="critical",
                source="web-app",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        critical = [a for a in alerts_total if a["alert_type"] == "repeated_critical_errors"]
        assert len(critical) == 0

    def test_non_critical_server_error_ignored(self, engine):
        """server_error with severity 'warning' should not count."""
        alerts_total = []

        for i in range(10):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="server_error",
                severity="warning",
                source="web-app",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        critical = [a for a in alerts_total if a["alert_type"] == "repeated_critical_errors"]
        assert len(critical) == 0

    def test_different_sources_independent(self, engine):
        """3 critical errors each from web-app and server-monitor → 2 alerts."""
        alerts_total = []

        for source in ["web-app", "server-monitor"]:
            for i in range(3):
                ts = f"2026-08-12T10:00:{i * 10:02d}Z"
                event = _make_event(
                    event_type="server_error",
                    severity="critical",
                    source=source,
                    timestamp=ts,
                )
                alerts = engine.process_event(event)
                alerts_total.extend(alerts)

        critical = [a for a in alerts_total if a["alert_type"] == "repeated_critical_errors"]
        assert len(critical) == 2


# ============================================================
# RULE 3: UNUSUAL EVENT RATE
# ============================================================

class TestEventRateDetection:
    """Tests for unusual event rate detection rule."""

    def test_high_rate_triggers(self):
        """20 events from same device in 30s → 1 alert."""
        engine = DetectionEngine(event_rate_threshold=20, event_rate_window=30)
        alerts_total = []

        for i in range(20):
            ts = f"2026-08-12T10:00:{i:02d}Z"
            event = _make_event(
                event_type="network_activity",
                severity="info",
                device_id="DEV-001",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        rate = [a for a in alerts_total if a["alert_type"] == "unusual_event_rate"]
        assert len(rate) == 1
        assert rate[0]["severity"] == "warning"
        assert rate[0]["related_device_id"] == "DEV-001"

    def test_below_rate_no_alert(self):
        """19 events from same device in 30s → no alert."""
        engine = DetectionEngine(event_rate_threshold=20, event_rate_window=30)
        alerts_total = []

        for i in range(19):
            ts = f"2026-08-12T10:00:{i:02d}Z"
            event = _make_event(
                event_type="network_activity",
                severity="info",
                device_id="DEV-001",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        rate = [a for a in alerts_total if a["alert_type"] == "unusual_event_rate"]
        assert len(rate) == 0


# ============================================================
# ENGINE GENERAL TESTS
# ============================================================

class TestEngineGeneral:
    """General tests for the DetectionEngine."""

    def test_total_alerts_counter(self, engine):
        """total_alerts tracks all alerts across all rules."""
        for i in range(5):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            engine.process_event(event)

        assert engine.total_alerts == 1

    def test_reset_clears_state(self, engine):
        """reset() should clear all detection state."""
        for i in range(3):
            ts = f"2026-08-12T10:00:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            engine.process_event(event)

        engine.reset()
        assert engine.total_alerts == 0

        # After reset, 5 more failures should trigger again.
        alerts_total = []
        for i in range(5):
            ts = f"2026-08-12T10:01:{i * 5:02d}Z"
            event = _make_event(
                event_type="login_failure",
                ip_address="192.168.1.10",
                timestamp=ts,
            )
            alerts = engine.process_event(event)
            alerts_total.extend(alerts)

        assert len(alerts_total) == 1

    def test_deterministic_same_input(self, engine):
        """Same input sequence produces same result."""
        def run_sequence():
            eng = DetectionEngine()
            total = []
            for i in range(5):
                ts = f"2026-08-12T10:00:{i * 5:02d}Z"
                event = _make_event(
                    event_type="login_failure",
                    ip_address="192.168.1.10",
                    timestamp=ts,
                )
                alerts = eng.process_event(event)
                total.extend(alerts)
            return len(total), total[0]["alert_type"] if total else None

        r1 = run_sequence()
        r2 = run_sequence()
        assert r1[0] == r2[0]
        assert r1[1] == r2[1]
