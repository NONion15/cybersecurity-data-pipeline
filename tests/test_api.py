"""
Tests for the Backend API endpoints.

Run with:
    pytest tests/test_api.py -v
"""

import pytest
from fastapi.testclient import TestClient

from api.main import app
from consumer.storage import LocalStorage
from consumer.quarantine import create_quarantine_record
from detectors.rules import create_alert


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def client():
    """Create a FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def populated_storage(tmp_path, monkeypatch):
    """Create a LocalStorage with sample data and patch the API to use it."""
    storage = LocalStorage(str(tmp_path))

    # Write sample events.
    events = [
        {
            "event_id": f"evt-{i}",
            "timestamp": "2026-08-12T10:00:00Z",
            "event_type": "login_failure",
            "severity": "warning",
            "source": "auth-service",
            "user_id": "user_001",
            "ip_address": "192.168.1.10",
            "device_id": "DEV-001",
            "message": f"Failed login #{i}",
            "schema_version": "1.0",
        }
        for i in range(5)
    ]
    storage.write_events(events, "2026-08-12", "login_failure")

    # Write a quarantine record.
    qr = create_quarantine_record({"bad": "data"}, "INVALID_EVENT_TYPE", "test error")
    storage.write_quarantine([qr], "2026-08-12")

    # Write an alert.
    alert = create_alert(
        alert_type="brute_force",
        severity="critical",
        rule_name="Brute-Force Login Detection",
        message="Test brute-force alert",
        event_count=5,
        time_window_seconds=60,
        related_ip_address="192.168.1.10",
    )
    storage.write_alerts([alert], "2026-08-12")

    # Monkey-patch the API's storage instance.
    import api.main as api_module
    monkeypatch.setattr(api_module, "storage", storage)

    return storage


# ============================================================
# HEALTH ENDPOINT
# ============================================================

class TestHealthEndpoint:
    """Tests for GET /health."""

    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_json_shape(self, client):
        data = client.get("/health").json()
        assert "status" in data
        assert "storage_mode" in data
        assert "storage_available" in data

    def test_health_with_data(self, client, populated_storage):
        data = client.get("/health").json()
        assert data["status"] == "ok"
        assert data["storage_available"] is True
        assert data["events_stored"] == 5
        assert data["alerts_stored"] == 1
        assert data["quarantine_stored"] == 1


# ============================================================
# EVENTS ENDPOINT
# ============================================================

class TestEventsEndpoint:
    """Tests for GET /api/events."""

    def test_events_empty(self, client):
        resp = client.get("/api/events")
        assert resp.status_code == 200
        # May or may not be empty depending on shared data dir.

    def test_events_with_data(self, client, populated_storage):
        data = client.get("/api/events").json()
        assert len(data) == 5
        assert data[0]["event_type"] == "login_failure"

    def test_events_limit(self, client, populated_storage):
        data = client.get("/api/events?limit=2").json()
        assert len(data) == 2

    def test_events_valid_json(self, client, populated_storage):
        data = client.get("/api/events").json()
        for event in data:
            assert "event_id" in event
            assert "timestamp" in event
            assert "event_type" in event
            assert "severity" in event
            assert "ip_address" in event


# ============================================================
# ALERTS ENDPOINT
# ============================================================

class TestAlertsEndpoint:
    """Tests for GET /api/alerts."""

    def test_alerts_with_data(self, client, populated_storage):
        data = client.get("/api/alerts").json()
        assert len(data) == 1
        assert data[0]["alert_type"] == "brute_force"
        assert data[0]["severity"] == "critical"

    def test_alert_fields(self, client, populated_storage):
        alert = client.get("/api/alerts").json()[0]
        assert "alert_id" in alert
        assert "detected_at" in alert
        assert "event_count" in alert
        assert "time_window_seconds" in alert
        assert "rule_name" in alert
        assert "message" in alert


# ============================================================
# METRICS ENDPOINT
# ============================================================

class TestMetricsEndpoint:
    """Tests for GET /api/metrics."""

    def test_metrics_shape(self, client):
        data = client.get("/api/metrics").json()
        assert "status" in data
        assert "storage_mode" in data
        assert "failed_login_count" in data
        assert "critical_alert_count" in data
        assert "suspicious_ip_count" in data

    def test_metrics_with_data(self, client, populated_storage):
        data = client.get("/api/metrics").json()
        assert data["status"] == "ok"
        assert data["events_valid"] == 5
        assert data["events_quarantined"] == 1
        assert data["alerts_created"] == 1
        assert data["failed_login_count"] == 5
        assert data["critical_alert_count"] == 1
        assert data["suspicious_ip_count"] == 1


# ============================================================
# SUSPICIOUS IPS ENDPOINT
# ============================================================

class TestSuspiciousIPsEndpoint:
    """Tests for GET /api/top-suspicious-ips."""

    def test_suspicious_ips_with_data(self, client, populated_storage):
        data = client.get("/api/top-suspicious-ips").json()
        assert len(data) >= 1
        assert data[0]["ip_address"] == "192.168.1.10"
        assert data[0]["failed_login_count"] == 5
        assert data[0]["alert_count"] == 1


# ============================================================
# DEMO ENDPOINTS
# ============================================================

class TestDemoEndpoints:
    """Tests for POST /api/demo/* endpoints."""

    def test_demo_normal_traffic(self, client):
        resp = client.post("/api/demo/normal-traffic")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "info"
        assert data["mode"] == "normal"
        assert "producer" in data["message"].lower()

    def test_demo_brute_force(self, client):
        resp = client.post("/api/demo/brute-force")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "info"
        assert data["mode"] == "brute-force"
        assert "brute" in data["message"].lower()


# ============================================================
# SECURITY TESTS
# ============================================================

class TestAPISecurity:
    """Tests ensuring no credentials or internal details leak."""

    def test_no_credentials_in_health(self, client, populated_storage):
        resp = client.get("/health").text
        assert "localhost:9092" not in resp  # no Kafka broker
        assert "/cybersec" not in resp  # no HDFS path
        assert "password" not in resp.lower()

    def test_no_credentials_in_metrics(self, client, populated_storage):
        resp = client.get("/api/metrics").text
        assert "localhost:9092" not in resp
        assert "password" not in resp.lower()

    def test_cors_headers(self, client):
        resp = client.options(
            "/health",
            headers={"Origin": "http://localhost:3000"},
        )
        # CORS should be configured.
        assert resp.status_code in (200, 405)
