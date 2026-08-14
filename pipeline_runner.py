import argparse
import time
import logging
import random
from typing import List, Dict, Any
from datetime import datetime, timezone

from producer.event_generator import (
    generate_normal_event,
    generate_brute_force_event,
    generate_server_error_event
)
from producer.schema import generate_synthetic_ip
from consumer.validator import validate_event
from consumer.quarantine import create_quarantine_record
from consumer.storage import create_storage
from consumer.metrics import PipelineMetrics
from detectors.rules import DetectionEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("pipeline_runner")

def run_pipeline(mode: str, rate: float, count: int, continuous: bool):
    logger.info(f"Starting standalone pipeline in {mode} mode.")
    logger.info(f"Target rate: {rate} events/sec. Count: {count}. Continuous: {continuous}")

    storage = create_storage()
    metrics = PipelineMetrics()
    detector = DetectionEngine()

    brute_force_ip = generate_synthetic_ip()
    
    events_generated = 0
    sleep_time = 1.0 / rate if rate > 0 else 0

    valid_events_buffer = []
    quarantine_buffer = []
    alerts_buffer = []

    def flush_buffers():
        event_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        events_by_type: Dict[str, List[Dict[str, Any]]] = {}
        for ev in valid_events_buffer:
            ev_type = ev.get("event_type", "unknown")
            events_by_type.setdefault(ev_type, []).append(ev)
            
        for ev_type, evs in events_by_type.items():
            if storage.write_events(evs, event_date, ev_type):
                metrics.increment('storage_writes')
            else:
                metrics.increment('storage_failures')
            
        if quarantine_buffer:
            if storage.write_quarantine(quarantine_buffer, event_date):
                metrics.increment('storage_writes')
            else:
                metrics.increment('storage_failures')
            
        if alerts_buffer:
            if storage.write_alerts(alerts_buffer, event_date):
                metrics.increment('storage_writes')
            else:
                metrics.increment('storage_failures')
            
        valid_events_buffer.clear()
        quarantine_buffer.clear()
        alerts_buffer.clear()

    start_time = time.time()
    last_metrics_log = start_time

    while continuous or events_generated < count:
        loop_start = time.time()
        
        if mode == "normal":
            event = generate_normal_event()
        elif mode == "brute-force":
            event = generate_brute_force_event(brute_force_ip)
        elif mode == "server-errors":
            event = generate_server_error_event("web-app")
        elif mode == "mixed":
            rand_val = random.random()
            if rand_val < 0.7:
                event = generate_normal_event()
            elif rand_val < 0.85:
                event = generate_brute_force_event(brute_force_ip)
            else:
                event = generate_server_error_event("web-app")
        else:
            logger.error(f"Unknown mode: {mode}")
            return
            
        events_generated += 1
        metrics.increment('received')

        validation_result = validate_event(event)

        if validation_result.is_valid:
            valid_events_buffer.append(event)
            metrics.increment('valid')
            
            alerts = detector.process_event(event)
            for alert in alerts:
                alerts_buffer.append(alert)
                metrics.increment('alerts_created')
        else:
            q_record = create_quarantine_record(
                event,
                validation_result.error_code or "UNKNOWN",
                validation_result.error_reason or "Unknown reason"
            )
            quarantine_buffer.append(q_record)
            metrics.increment('quarantined')

        if len(valid_events_buffer) >= 100 or len(quarantine_buffer) >= 100 or len(alerts_buffer) >= 100:
            flush_buffers()

        now = time.time()
        if now - last_metrics_log >= 10:
            metrics.log_summary()
            last_metrics_log = now

        elapsed = time.time() - loop_start
        if sleep_time > elapsed:
            time.sleep(sleep_time - elapsed)

    flush_buffers()
    
    metrics.log_summary()
    logger.info("Pipeline runner finished.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Standalone Pipeline Runner")
    parser.add_argument("--mode", choices=["normal", "brute-force", "server-errors", "mixed"], default="normal")
    parser.add_argument("--rate", type=float, default=10.0, help="Events per second")
    parser.add_argument("--count", type=int, default=200, help="Number of events to generate")
    parser.add_argument("--continuous", action="store_true", help="Run continuously")
    
    args = parser.parse_args()
    run_pipeline(args.mode, args.rate, args.count, args.continuous)
