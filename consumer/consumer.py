"""
Cybersecurity Event Consumer — reads, validates, and stores events from Kafka.

Usage:
    python -m consumer.consumer

The consumer reads security events from Kafka, validates each one against
the Phase 2 event schema, routes valid events to storage and invalid events
to quarantine, and logs pipeline metrics.

Original consumer logic by rcodes-ix (commits f766e64 .. 2a94f75).
Refactored for validation, quarantine, structured logging, and metrics.
"""

# ============================================================
# IMPORTS
# ============================================================

import os
import sys
import json
import signal
import logging
import argparse
from typing import Optional

from kafka import KafkaConsumer

from consumer.validator import validate_event
from consumer.quarantine import create_quarantine_record, QuarantineBuffer
from consumer.storage import create_storage, StorageBackend
from consumer.metrics import PipelineMetrics
from detectors.rules import DetectionEngine


# ============================================================
# LOGGING SETUP
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger("consumer")


# ============================================================
# GRACEFUL SHUTDOWN
# ============================================================

_shutdown_requested = False


def _handle_shutdown(signum, frame):
    """Handle SIGINT/SIGTERM for a clean exit."""
    global _shutdown_requested
    _shutdown_requested = True
    logger.info("Shutdown signal received — finishing current cycle …")


signal.signal(signal.SIGINT, _handle_shutdown)
signal.signal(signal.SIGTERM, _handle_shutdown)


# ============================================================
# CONFIGURATION
# ============================================================

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments with sensible defaults from env vars."""

    parser = argparse.ArgumentParser(
        description="Cybersecurity Event Consumer — validates and stores events from Kafka",
    )

    parser.add_argument(
        "--broker",
        default=os.getenv("KAFKA_BROKER", "localhost:9092"),
        help="Kafka bootstrap server (default: localhost:9092)",
    )

    parser.add_argument(
        "--topic",
        default=os.getenv("KAFKA_TOPIC", "security-events"),
        help="Kafka topic name (default: security-events)",
    )

    parser.add_argument(
        "--group-id",
        default=os.getenv("KAFKA_GROUP_ID", "security-consumers"),
        help="Kafka consumer group ID (default: security-consumers)",
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=int(os.getenv("CONSUMER_BATCH_SIZE", "10")),
        help="Number of events to buffer before writing a batch (default: 10)",
    )

    parser.add_argument(
        "--metrics-interval",
        type=int,
        default=int(os.getenv("CONSUMER_METRICS_INTERVAL", "50")),
        help="Log metrics every N received events (default: 50)",
    )

    return parser.parse_args()


# ============================================================
# KAFKA CONSUMER FACTORY
# ============================================================

def create_kafka_consumer(
    broker: str, topic: str, group_id: str
) -> Optional[KafkaConsumer]:
    """Create and return a KafkaConsumer, or None on failure.

    Offset commit strategy:
        auto_offset_reset="earliest" ensures no events are missed on
        first start.  enable_auto_commit=True (default) commits offsets
        periodically.  This means on crash/restart, a small number of
        events may be reprocessed.  For this educational prototype, that
        trade-off is acceptable and documented — deduplication is a
        future improvement.
    """
    try:
        consumer = KafkaConsumer(
            topic,
            bootstrap_servers=broker,
            group_id=group_id,
            auto_offset_reset="earliest",
            # enable_auto_commit=True is the default.
            # Offsets are committed periodically (every 5s by default).
            # On crash, events since the last commit may be reprocessed.
            # This is acceptable for this prototype.
            value_deserializer=lambda x: x,  # raw bytes — we decode manually
            consumer_timeout_ms=1000,  # return from poll every 1s to check shutdown
        )
        logger.info(
            "Connected to Kafka — broker=%s, topic=%s, group=%s",
            broker, topic, group_id,
        )
        return consumer

    except Exception as exc:
        logger.error("Failed to connect to Kafka at %s: %s", broker, exc)
        return None


# ============================================================
# EVENT PROCESSING
# ============================================================

def decode_message(raw_value: bytes) -> tuple[Optional[dict], Optional[str]]:
    """Decode raw Kafka message bytes into a Python dict.

    Returns:
        (event_dict, None) on success.
        (None, error_reason) if the bytes are not valid JSON.
    """
    try:
        text = raw_value.decode("utf-8")
        event = json.loads(text)
        return event, None
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"Malformed JSON: {exc}"


def flush_event_buffer(
    buffer: list[dict],
    storage: StorageBackend,
    metrics: PipelineMetrics,
) -> None:
    """Group buffered valid events by date+type and write to storage."""

    if not buffer:
        return

    # Group events by (event_date, event_type) for partitioned writes.
    groups: dict[tuple[str, str], list[dict]] = {}
    for event in buffer:
        event_date = event.get("timestamp", "")[:10] or "unknown"
        event_type = event.get("event_type", "unknown")
        key = (event_date, event_type)
        groups.setdefault(key, []).append(event)

    for (event_date, event_type), events in groups.items():
        success = storage.write_events(events, event_date, event_type)
        if success:
            metrics.increment("storage_writes")
            logger.info(
                "Wrote %d events — date=%s, type=%s",
                len(events), event_date, event_type,
            )
        else:
            metrics.increment("storage_failures")
            logger.error(
                "Failed to write %d events — date=%s, type=%s",
                len(events), event_date, event_type,
            )


def flush_quarantine_buffer(
    quarantine: QuarantineBuffer,
    storage: StorageBackend,
    metrics: PipelineMetrics,
) -> None:
    """Write buffered quarantine records to storage."""

    records = quarantine.flush()
    if not records:
        return

    # Use today's date for the quarantine partition.
    from datetime import datetime, timezone
    event_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    success = storage.write_quarantine(records, event_date)
    if success:
        metrics.increment("storage_writes")
        logger.info("Wrote %d quarantine records — date=%s", len(records), event_date)
    else:
        metrics.increment("storage_failures")
        logger.error("Failed to write %d quarantine records", len(records))


def _flush_alert_buffer(
    alert_buffer: list[dict],
    storage: StorageBackend,
    metrics: PipelineMetrics,
) -> None:
    """Write buffered alerts to storage."""

    if not alert_buffer:
        return

    from datetime import datetime, timezone
    event_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    success = storage.write_alerts(alert_buffer, event_date)
    if success:
        metrics.increment("storage_writes")
        logger.info("Wrote %d alerts — date=%s", len(alert_buffer), event_date)
    else:
        metrics.increment("storage_failures")
        logger.error("Failed to write %d alerts", len(alert_buffer))


# ============================================================
# MAIN LOOP
# ============================================================

def run(args: argparse.Namespace) -> None:
    """Main consumer loop — read, validate, and store events."""

    # --- Initialize storage ---
    storage = create_storage()
    logger.info("Storage mode: %s", storage.mode_name)

    # --- Initialize Kafka consumer ---
    consumer = create_kafka_consumer(args.broker, args.topic, args.group_id)
    if consumer is None:
        logger.error("Cannot start without Kafka. Exiting.")
        sys.exit(1)

    # --- Initialize pipeline state ---
    metrics = PipelineMetrics()
    quarantine = QuarantineBuffer()
    valid_buffer: list[dict] = []
    alert_buffer: list[dict] = []
    detection_engine = DetectionEngine()

    logger.info(
        "Consumer started — batch_size=%d, metrics_interval=%d",
        args.batch_size, args.metrics_interval,
    )
    logger.info(
        "Detection engine active — brute_force=%d/%ds, critical_errors=%d/%ds, event_rate=%d/%ds",
        detection_engine.brute_force_threshold, detection_engine.brute_force_window,
        detection_engine.critical_error_threshold, detection_engine.critical_error_window,
        detection_engine.event_rate_threshold, detection_engine.event_rate_window,
    )

    try:
        while not _shutdown_requested:
            # KafkaConsumer with consumer_timeout_ms returns from the
            # iterator after 1 second of silence, letting us check
            # _shutdown_requested regularly.
            for message in consumer:
                if _shutdown_requested:
                    break

                metrics.increment("received")

                # --- Step 1: Decode raw bytes ---
                event, decode_error = decode_message(message.value)

                if decode_error is not None:
                    # Malformed JSON — quarantine the raw bytes as a string.
                    metrics.increment("malformed_json")
                    metrics.increment("quarantined")
                    record = create_quarantine_record(
                        original_event=message.value.decode("utf-8", errors="replace"),
                        error_code="MALFORMED_JSON",
                        error_reason=decode_error,
                    )
                    quarantine.add(record)
                    continue

                # --- Step 2: Validate against schema ---
                result = validate_event(event)

                if not result.is_valid:
                    metrics.increment("quarantined")
                    record = create_quarantine_record(
                        original_event=event,
                        error_code=result.error_code,
                        error_reason=result.error_reason,
                    )
                    quarantine.add(record)
                    continue

                # --- Step 3: Buffer valid event ---
                metrics.increment("valid")
                valid_buffer.append(event)

                logger.debug(
                    "Valid event: [%s] %s from %s (IP: %s)",
                    event.get("severity", "?").upper(),
                    event.get("event_type", "?"),
                    event.get("source", "?"),
                    event.get("ip_address", "?"),
                )

                # --- Step 4: Run detection rules ---
                alerts = detection_engine.process_event(event)
                for alert in alerts:
                    metrics.increment("alerts_created")
                    alert_buffer.append(alert)
                    logger.info(
                        "ALERT generated: [%s] %s — %s",
                        alert["severity"].upper(),
                        alert["alert_type"],
                        alert["message"],
                    )

                # --- Step 5: Flush when batch is full ---
                if len(valid_buffer) >= args.batch_size:
                    flush_event_buffer(valid_buffer, storage, metrics)
                    valid_buffer = []

                if quarantine.count >= args.batch_size:
                    flush_quarantine_buffer(quarantine, storage, metrics)

                if len(alert_buffer) >= args.batch_size:
                    _flush_alert_buffer(alert_buffer, storage, metrics)
                    alert_buffer = []

                # --- Step 6: Periodic metrics ---
                metrics.log_periodic(every_n=args.metrics_interval)

    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received.")

    finally:
        # --- Flush remaining buffers ---
        if valid_buffer:
            logger.info("Flushing %d remaining valid events …", len(valid_buffer))
            flush_event_buffer(valid_buffer, storage, metrics)

        if quarantine.count > 0:
            logger.info("Flushing %d remaining quarantine records …", quarantine.count)
            flush_quarantine_buffer(quarantine, storage, metrics)

        if alert_buffer:
            logger.info("Flushing %d remaining alerts …", len(alert_buffer))
            _flush_alert_buffer(alert_buffer, storage, metrics)

        # --- Final metrics ---
        metrics.log_summary()

        # --- Close Kafka ---
        consumer.close()
        logger.info("Consumer stopped.")


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    args = parse_args()
    run(args)
