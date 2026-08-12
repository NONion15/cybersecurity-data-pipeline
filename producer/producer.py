"""
Cybersecurity Event Producer — sends synthetic security events to Kafka.

Usage:
    python -m producer.producer --mode normal --rate 2
    python -m producer.producer --mode brute-force
    python -m producer.producer --mode server-errors

The producer reads configuration from environment variables (see .env.example)
and command-line arguments.  CLI arguments override environment defaults.

Original producer logic by rcodes-ix (commits f766e64 .. 2a94f75).
Refactored for modularity, configurability, and error handling.
"""

# ============================================================
# IMPORTS
# ============================================================

import os
import sys
import json
import time
import signal
import logging
import argparse
from typing import Optional

from kafka import KafkaProducer

from producer.schema import generate_synthetic_ip
from producer.event_generator import (
    generate_normal_event,
    generate_brute_force_event,
    generate_server_error_event,
)


# ============================================================
# LOGGING SETUP
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger("producer")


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
        description="Cybersecurity Event Producer — sends synthetic events to Kafka",
    )

    parser.add_argument(
        "--mode",
        choices=["normal", "brute-force", "server-errors"],
        default=os.getenv("PRODUCER_MODE", "normal"),
        help="Simulation mode (default: normal)",
    )

    parser.add_argument(
        "--rate",
        type=float,
        default=float(os.getenv("PRODUCER_RATE", "2")),
        help="Events per second (default: 2)",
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
        "--count",
        type=int,
        default=None,
        help="Stop after N events (default: unlimited)",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Print events to console instead of sending to Kafka",
    )

    return parser.parse_args()


# ============================================================
# KAFKA PRODUCER FACTORY
# ============================================================

def create_kafka_producer(broker: str) -> Optional[KafkaProducer]:
    """Create and return a KafkaProducer, or None on failure.

    Args:
        broker: Kafka bootstrap server address (e.g. 'localhost:9092').
    """
    try:
        producer = KafkaProducer(
            bootstrap_servers=broker,
            value_serializer=lambda data: json.dumps(data).encode("utf-8"),
            key_serializer=lambda key: key.encode("utf-8") if key else None,
        )
        logger.info("Connected to Kafka broker at %s", broker)
        return producer

    except Exception as exc:
        logger.error("Failed to connect to Kafka at %s: %s", broker, exc)
        return None


# ============================================================
# EVENT DISPATCH
# ============================================================

def produce_event(mode: str, brute_force_ip: str) -> tuple[dict, Optional[str]]:
    """Generate one event based on the current mode.

    Returns:
        A tuple of (event_dict, kafka_key).
        kafka_key is the ip_address for login events, else None.
    """

    if mode == "brute-force":
        event = generate_brute_force_event(brute_force_ip)
    elif mode == "server-errors":
        event = generate_server_error_event()
    else:
        event = generate_normal_event()

    # Use ip_address as Kafka key for login events.
    # This keeps events from the same IP in the same partition,
    # which is important for the brute-force detection rule.
    kafka_key = None
    if event["event_type"] in ("login_success", "login_failure"):
        kafka_key = event["ip_address"]

    return event, kafka_key


# ============================================================
# MAIN LOOP
# ============================================================

def run(args: argparse.Namespace) -> None:
    """Main producer loop — generate and send events until shutdown."""

    producer = None
    if args.dry_run:
        logger.info("Dry-run mode — events will be printed, not sent to Kafka.")
    else:
        producer = create_kafka_producer(args.broker)
        if producer is None:
            logger.error("Cannot start without Kafka. Exiting.")
            sys.exit(1)

    # For brute-force mode, fix one IP so the detection rule can fire.
    brute_force_ip = generate_synthetic_ip()

    delay = 1.0 / args.rate if args.rate > 0 else 1.0
    sent_count = 0

    logger.info(
        "Starting producer — mode=%s, rate=%.1f events/sec, topic=%s",
        args.mode, args.rate, args.topic,
    )

    if args.mode == "brute-force":
        logger.info("Brute-force target IP: %s", brute_force_ip)

    try:
        while not _shutdown_requested:
            # Check event limit
            if args.count is not None and sent_count >= args.count:
                logger.info("Reached event limit (%d). Stopping.", args.count)
                break

            event, kafka_key = produce_event(args.mode, brute_force_ip)

            if args.dry_run:
                sent_count += 1
                print(json.dumps(event, indent=2))
                logger.info(
                    "Dry-run #%d [%s] %s — %s (IP: %s)",
                    sent_count,
                    event["severity"].upper(),
                    event["event_type"],
                    event["source"],
                    event["ip_address"],
                )
            else:
                try:
                    producer.send(
                        args.topic,
                        key=kafka_key,
                        value=event,
                    )
                    sent_count += 1

                    logger.info(
                        "Sent #%d [%s] %s — %s (IP: %s)",
                        sent_count,
                        event["severity"].upper(),
                        event["event_type"],
                        event["source"],
                        event["ip_address"],
                    )

                except Exception as exc:
                    logger.error("Failed to send event: %s", exc)

            time.sleep(delay)

    finally:
        if producer is not None:
            # Flush any remaining events in the Kafka internal buffer.
            logger.info("Flushing Kafka buffer …")
            producer.flush(timeout=5)
            producer.close()
        logger.info("Producer stopped. Total events sent: %d", sent_count)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    args = parse_args()
    run(args)