"""
Quarantine module for handling invalid events that fail validation.

This module provides functionality to capture, log, and buffer invalid
events for later inspection or reprocessing.
"""

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger('consumer.quarantine')

def create_quarantine_record(original_event: Any, error_code: str, error_reason: str) -> dict:
    """
    Create a quarantine record for an invalid event.
    
    Args:
        original_event: The original payload as received.
        error_code: A machine-readable error code (e.g., "INVALID_EVENT_TYPE").
        error_reason: A human-readable explanation of why it failed.
        
    Returns:
        A dictionary containing the quarantine metadata and original event.
    """
    return {
        "quarantined_at": datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z'),
        "error_code": error_code,
        "error_reason": error_reason,
        "original_event": original_event
    }

class QuarantineBuffer:
    """
    A buffer that temporarily stores quarantine records.
    """
    
    def __init__(self):
        """Initialize an empty quarantine buffer."""
        self._buffer: list[dict] = []
        self._total_quarantined: int = 0
        
    def add(self, record: dict) -> None:
        """
        Add a quarantine record to the buffer and log a warning.
        
        Args:
            record: The quarantine record dictionary.
        """
        self._buffer.append(record)
        self._total_quarantined += 1
        logger.warning(
            "Event quarantined: [%s] %s", 
            record.get("error_code", "UNKNOWN_ERROR"), 
            record.get("error_reason", "No reason provided")
        )
        
    def flush(self) -> list[dict]:
        """
        Return all buffered records and clear the buffer.
        
        Returns:
            A list of the quarantined records.
        """
        records = self._buffer
        self._buffer = []
        return records
        
    @property
    def count(self) -> int:
        """Return the current number of buffered records."""
        return len(self._buffer)
        
    @property
    def total_quarantined(self) -> int:
        """Return the total number of records ever added."""
        return self._total_quarantined
