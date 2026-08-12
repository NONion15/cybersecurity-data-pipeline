"""
Tests for consumer validation, quarantine, storage, and metrics modules.

Run with:
    pytest tests/test_validator.py -v
"""

import json
import shutil
import tempfile

import pytest

from consumer.validator import validate_event, ValidationResult
from consumer.quarantine import create_quarantine_record, QuarantineBuffer
from consumer.storage import LocalStorage
from consumer.metrics import PipelineMetrics
from consumer.consumer import decode_message


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def valid_event() -> dict:
    """A fully valid event matching the Phase 2 schema."""
    return {
        "event_id": "550e8400-e29b-41d4-a716-446655440000",
        "timestamp": "2026-08-12T10:00:00Z",
        "event_type": "login_failure",
        "severity": "warning",
        "source": "auth-service",
        "user_id": "user_001",
        "ip_address": "192.168.1.10",
        "device_id": "DEV-001",
        "message": "Failed login attempt",
        "schema_version": "1.0",
    }


@pytest.fixture
def local_storage(tmp_path):
    """Create a LocalStorage instance backed by a temp directory."""
    return LocalStorage(str(tmp_path))


# ============================================================
# VALIDATOR TESTS
# ============================================================

class TestValidator:
    """Tests for consumer.validator.validate_event."""

    def test_valid_event_passes(self, valid_event):
        result = validate_event(valid_event)
        assert result.is_valid is True
        assert result.error_code is None
        assert result.error_reason is None

    def test_not_a_dict_string(self):
        result = validate_event("this is not a dict")
        assert result.is_valid is False
        assert result.error_code == "NOT_A_DICT"

    def test_not_a_dict_none(self):
        result = validate_event(None)
        assert result.is_valid is False
        assert result.error_code == "NOT_A_DICT"

    def test_not_a_dict_list(self):
        result = validate_event([{"event_id": "test"}])
        assert result.is_valid is False
        assert result.error_code == "NOT_A_DICT"

    def test_missing_required_field_ip_address(self, valid_event):
        del valid_event["ip_address"]
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "MISSING_REQUIRED_FIELD"
        assert "ip_address" in result.error_reason

    def test_missing_required_field_event_type(self, valid_event):
        del valid_event["event_type"]
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "MISSING_REQUIRED_FIELD"
        assert "event_type" in result.error_reason

    def test_missing_required_field_timestamp(self, valid_event):
        del valid_event["timestamp"]
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "MISSING_REQUIRED_FIELD"
        assert "timestamp" in result.error_reason

    def test_invalid_event_type(self, valid_event):
        valid_event["event_type"] = "hacking"
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_EVENT_TYPE"
        assert "hacking" in result.error_reason

    def test_invalid_severity(self, valid_event):
        valid_event["severity"] = "extreme"
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_SEVERITY"

    def test_invalid_source(self, valid_event):
        valid_event["source"] = "unknown-system"
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_SOURCE"

    def test_invalid_schema_version(self, valid_event):
        valid_event["schema_version"] = "2.0"
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_SCHEMA_VERSION"

    def test_invalid_timestamp_no_z(self, valid_event):
        valid_event["timestamp"] = "2026-08-12 10:00:00"
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_TIMESTAMP"

    def test_invalid_timestamp_offset(self, valid_event):
        valid_event["timestamp"] = "2026-08-12T10:00:00+02:00"
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_TIMESTAMP"

    def test_invalid_ip_address(self, valid_event):
        valid_event["ip_address"] = "not-an-ip"
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_IP_ADDRESS"

    def test_invalid_event_id_empty(self, valid_event):
        valid_event["event_id"] = ""
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_EVENT_ID"

    def test_invalid_event_id_whitespace(self, valid_event):
        valid_event["event_id"] = "   "
        result = validate_event(valid_event)
        assert result.is_valid is False
        assert result.error_code == "INVALID_EVENT_ID"

    def test_user_id_null_is_allowed(self, valid_event):
        """user_id is optional — null should not cause a validation failure."""
        valid_event["user_id"] = None
        result = validate_event(valid_event)
        assert result.is_valid is True

    def test_all_valid_event_types(self, valid_event):
        """Every allowed event_type should pass validation."""
        for etype in [
            "login_success", "login_failure", "network_activity",
            "server_error", "suspicious_behavior",
        ]:
            valid_event["event_type"] = etype
            result = validate_event(valid_event)
            assert result.is_valid is True, f"{etype} should be valid"

    def test_all_valid_severities(self, valid_event):
        """Every allowed severity should pass validation."""
        for sev in ["info", "warning", "high", "critical"]:
            valid_event["severity"] = sev
            result = validate_event(valid_event)
            assert result.is_valid is True, f"{sev} should be valid"


# ============================================================
# QUARANTINE TESTS
# ============================================================

class TestQuarantine:
    """Tests for consumer.quarantine."""

    def test_create_quarantine_record_fields(self):
        record = create_quarantine_record(
            original_event={"bad": "data"},
            error_code="TEST_ERROR",
            error_reason="This is a test error",
        )
        assert record["error_code"] == "TEST_ERROR"
        assert record["error_reason"] == "This is a test error"
        assert record["original_event"] == {"bad": "data"}
        assert record["quarantined_at"].endswith("Z")

    def test_create_quarantine_record_preserves_raw_string(self):
        record = create_quarantine_record(
            original_event="this is not json at all",
            error_code="MALFORMED_JSON",
            error_reason="Could not parse JSON",
        )
        assert record["original_event"] == "this is not json at all"

    def test_quarantine_buffer_lifecycle(self):
        buf = QuarantineBuffer()
        assert buf.count == 0
        assert buf.total_quarantined == 0

        record = create_quarantine_record({"x": 1}, "ERR", "test")
        buf.add(record)
        assert buf.count == 1
        assert buf.total_quarantined == 1

        buf.add(create_quarantine_record({"x": 2}, "ERR", "test2"))
        assert buf.count == 2
        assert buf.total_quarantined == 2

        flushed = buf.flush()
        assert len(flushed) == 2
        assert buf.count == 0
        assert buf.total_quarantined == 2  # total survives flush


# ============================================================
# METRICS TESTS
# ============================================================

class TestMetrics:
    """Tests for consumer.metrics.PipelineMetrics."""

    def test_initial_values(self):
        m = PipelineMetrics()
        s = m.summary()
        for val in s.values():
            assert val == 0

    def test_increment(self):
        m = PipelineMetrics()
        m.increment("received")
        m.increment("valid", 5)
        assert m.summary()["received"] == 1
        assert m.summary()["valid"] == 5

    def test_increment_invalid_counter(self):
        m = PipelineMetrics()
        with pytest.raises(ValueError):
            m.increment("nonexistent")

    def test_summary_keys(self):
        m = PipelineMetrics()
        expected_keys = {
            "received", "valid", "quarantined", "alerts_created",
            "storage_writes", "storage_failures", "malformed_json",
        }
        assert set(m.summary().keys()) == expected_keys


# ============================================================
# STORAGE TESTS
# ============================================================

class TestLocalStorage:
    """Tests for consumer.storage.LocalStorage."""

    def test_mode_name(self, local_storage):
        assert local_storage.mode_name == "local"

    def test_write_and_read_events(self, local_storage, valid_event):
        ok = local_storage.write_events([valid_event], "2026-08-12", "login_failure")
        assert ok is True

        events = local_storage.read_events("2026-08-12", "login_failure", 100)
        assert len(events) == 1
        assert events[0]["event_id"] == valid_event["event_id"]

    def test_write_and_read_quarantine(self, local_storage):
        record = create_quarantine_record(
            {"bad": "data"}, "TEST_ERROR", "test reason"
        )
        ok = local_storage.write_quarantine([record], "2026-08-12")
        assert ok is True

        records = local_storage.read_quarantine("2026-08-12", 100)
        assert len(records) == 1
        assert records[0]["error_code"] == "TEST_ERROR"

    def test_write_and_read_alerts(self, local_storage):
        alert = {
            "alert_id": "alert-001",
            "alert_type": "brute_force",
            "severity": "critical",
        }
        ok = local_storage.write_alerts([alert], "2026-08-12")
        assert ok is True

        alerts = local_storage.read_alerts("2026-08-12", 100)
        assert len(alerts) == 1
        assert alerts[0]["alert_type"] == "brute_force"

    def test_read_empty_directory(self, local_storage):
        events = local_storage.read_events("2099-01-01", None, 100)
        assert events == []

    def test_write_does_not_overwrite(self, local_storage, valid_event):
        """Consecutive writes create separate batch files, not overwrite."""
        import time
        local_storage.write_events([valid_event], "2026-08-12", "login_failure")
        time.sleep(1.1)  # ensure different timestamp for batch filename
        valid_event["event_id"] = "different-id-for-second-batch"
        local_storage.write_events([valid_event], "2026-08-12", "login_failure")

        events = local_storage.read_events("2026-08-12", "login_failure", 100)
        assert len(events) == 2


# ============================================================
# DECODE MESSAGE TESTS
# ============================================================

class TestDecodeMessage:
    """Tests for consumer.consumer.decode_message."""

    def test_valid_json(self, valid_event):
        raw = json.dumps(valid_event).encode("utf-8")
        event, error = decode_message(raw)
        assert error is None
        assert event["event_id"] == valid_event["event_id"]

    def test_malformed_json(self):
        raw = b"this is not json"
        event, error = decode_message(raw)
        assert event is None
        assert "Malformed JSON" in error

    def test_invalid_utf8(self):
        raw = b"\x80\x81\x82\x83"
        event, error = decode_message(raw)
        assert event is None
        assert error is not None
