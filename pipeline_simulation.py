import os
import sys
import time
import queue
import signal
import logging
import threading
from datetime import datetime, timezone

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from producer.event_generator import (
    generate_normal_event,
    generate_brute_force_event,
    generate_server_error_event,
)
from producer.schema import generate_synthetic_ip
from consumer.validator import validate_event
from consumer.quarantine import create_quarantine_record, QuarantineBuffer
from consumer.storage import create_storage
from consumer.metrics import PipelineMetrics
from detectors.rules import DetectionEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger("simulation_pipeline")

class MockKafkaBroker:
    def __init__(self):
        self._queues = {}
        self._lock = threading.Lock()

    def produce(self, topic: str, key: str, value: dict):
        with self._lock:
            if topic not in self._queues:
                self._queues[topic] = queue.Queue()
        self._queues[topic].put((key, value))

    def consume(self, topic: str, timeout: float = 1.0):
        with self._lock:
            q = self._queues.get(topic)
        if not q:
            time.sleep(timeout)
            return None
        try:
            return q.get(timeout=timeout)
        except queue.Empty:
            return None

KAFKA_SIMULATOR = MockKafkaBroker()
TOPIC_NAME = "security-events"

_running = True
current_mode = "mixed"
mode_lock = threading.Lock()

def set_mode(mode: str):
    global current_mode
    with mode_lock:
        current_mode = mode
    logger.info("Pipeline mode changed to: %s", mode)

def producer_worker():
    logger.info("Producer thread started.")
    brute_force_ip = generate_synthetic_ip()
    
    while _running:
        with mode_lock:
            mode = current_mode

        if mode == "brute-force":
            event = generate_brute_force_event(brute_force_ip)
        elif mode == "server-errors":
            event = generate_server_error_event()
        elif mode == "normal":
            event = generate_normal_event()
        else:
            import random
            roll = random.random()
            if roll < 0.60:
                event = generate_normal_event()
            elif roll < 0.85:
                event = generate_brute_force_event(brute_force_ip)
            else:
                event = generate_server_error_event()

        key = event.get("ip_address")
        KAFKA_SIMULATOR.produce(TOPIC_NAME, key, event)
        time.sleep(0.08)

def consumer_worker():
    logger.info("Consumer & Detector thread started.")
    storage = create_storage()
    metrics = PipelineMetrics()
    quarantine = QuarantineBuffer()
    detection_engine = DetectionEngine()

    valid_buffer = []
    quarantine_buffer = []
    alert_buffer = []
    batch_size = 5

    while _running:
        item = KAFKA_SIMULATOR.consume(TOPIC_NAME, timeout=1.0)
        if not item:
            continue

        key, event = item
        metrics.increment("received")

        res = validate_event(event)
        if not res.is_valid:
            metrics.increment("quarantined")
            rec = create_quarantine_record(event, res.error_code, res.error_reason)
            quarantine_buffer.append(rec)
            continue

        metrics.increment("valid")
        valid_buffer.append(event)

        alerts = detection_engine.process_event(event)
        for alert in alerts:
            metrics.increment("alerts_created")
            alert_buffer.append(alert)
            logger.warning("ALERT DETECTED: [%s] %s", alert["severity"].upper(), alert["message"])

        if len(valid_buffer) >= batch_size:
            _flush_events(valid_buffer, storage, metrics)
            valid_buffer.clear()

        if len(quarantine_buffer) >= batch_size:
            _flush_quarantine(quarantine_buffer, storage, metrics)
            quarantine_buffer.clear()

        if len(alert_buffer) >= batch_size:
            _flush_alerts(alert_buffer, storage, metrics)
            alert_buffer.clear()

def _flush_events(buf, storage, metrics):
    groups = {}
    for ev in buf:
        d = ev.get("timestamp", "")[:10] or "unknown"
        t = ev.get("event_type", "unknown")
        groups.setdefault((d, t), []).append(ev)
    for (d, t), events in groups.items():
        if storage.write_events(events, d, t):
            metrics.increment("storage_writes")

def _flush_quarantine(buf, storage, metrics):
    d = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if storage.write_quarantine(buf, d):
        metrics.increment("storage_writes")

def _flush_alerts(buf, storage, metrics):
    d = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if storage.write_alerts(buf, d):
        metrics.increment("storage_writes")

def start_pipeline():
    logger.info("Operating in resilient simulated queue mode.")
    p_thread = threading.Thread(target=producer_worker, daemon=True)
    c_thread = threading.Thread(target=consumer_worker, daemon=True)
    p_thread.start()
    c_thread.start()
    logger.info("Pipeline simulation engine running in background.")
