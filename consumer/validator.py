import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

from producer.schema import VALID_EVENT_TYPES, VALID_SEVERITIES, VALID_SOURCES, SCHEMA_VERSION

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = [
    "event_id", "timestamp", "event_type", "severity", "source", 
    "ip_address", "device_id", "message", "schema_version"
]

@dataclass
class ValidationResult:
    """Represents the result of an event validation."""
    is_valid: bool
    error_code: Optional[str] = None
    error_reason: Optional[str] = None


def validate_event(event: Any) -> ValidationResult:
    """
    Validates an incoming security event against the event schema.
    
    Args:
        event (Any): The event payload to validate.
        
    Returns:
        ValidationResult: The result indicating if the event is valid, and an error code/reason if not.
    """
    # 1. Event is a dict
    if not isinstance(event, dict):
        return ValidationResult(
            is_valid=False, 
            error_code="NOT_A_DICT", 
            error_reason="Event must be a dictionary"
        )
        
    # 2. All required fields are present
    for field in REQUIRED_FIELDS:
        if field not in event:
            return ValidationResult(
                is_valid=False, 
                error_code="MISSING_REQUIRED_FIELD", 
                error_reason=f"Missing required field: {field}"
            )
            
    # 3. event_type is in allowed values
    event_type = event.get("event_type")
    if event_type not in VALID_EVENT_TYPES:
        return ValidationResult(
            is_valid=False,
            error_code="INVALID_EVENT_TYPE",
            error_reason=f"event_type '{event_type}' is not one of the allowed values"
        )
        
    # 4. severity is in allowed values
    severity = event.get("severity")
    if severity not in VALID_SEVERITIES:
        return ValidationResult(
            is_valid=False,
            error_code="INVALID_SEVERITY",
            error_reason=f"severity '{severity}' is not one of the allowed values"
        )
        
    # 5. source is in allowed values
    source = event.get("source")
    if source not in VALID_SOURCES:
        return ValidationResult(
            is_valid=False,
            error_code="INVALID_SOURCE",
            error_reason=f"source '{source}' is not one of the allowed values"
        )
        
    # 6. schema_version matches "1.0"
    schema_version = event.get("schema_version")
    if schema_version != "1.0":
        return ValidationResult(
            is_valid=False,
            error_code="INVALID_SCHEMA_VERSION",
            error_reason=f"schema_version '{schema_version}' does not match expected '1.0'"
        )
        
    # 7. timestamp is valid ISO-8601 UTC format
    timestamp = event.get("timestamp")
    if not isinstance(timestamp, str) or not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$", timestamp):
        return ValidationResult(
            is_valid=False,
            error_code="INVALID_TIMESTAMP",
            error_reason=f"timestamp '{timestamp}' is not valid ISO-8601 UTC format"
        )
        
    # 8. ip_address looks like a valid IPv4 address (basic regex check)
    ip_address = event.get("ip_address")
    if not isinstance(ip_address, str) or not re.match(r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$", ip_address):
        return ValidationResult(
            is_valid=False,
            error_code="INVALID_IP_ADDRESS",
            error_reason=f"ip_address '{ip_address}' is not a valid IPv4 address"
        )
        
    # 9. event_id is a non-empty string
    event_id = event.get("event_id")
    if not isinstance(event_id, str) or not event_id.strip():
        return ValidationResult(
            is_valid=False, 
            error_code="INVALID_EVENT_ID", 
            error_reason="event_id must be a non-empty string"
        )
        
    # All checks passed
    return ValidationResult(is_valid=True, error_code=None, error_reason=None)
