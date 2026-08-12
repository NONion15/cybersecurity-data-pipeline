# Real-Time Cyber Threat Intelligence Pipeline

This project is an educational prototype of a real-time cyber-event data pipeline. It demonstrates event streaming, validation, quarantine, historical storage, explainable rule-based alerting, and live monitoring. It provides a foundation for future Spark analytics and AI-based anomaly detection.

## Architecture Overview

```
Synthetic Security Events
        │
        ▼
┌─────────────────────┐
│   Event Producer    │  Python · Configurable modes
│   (producer.py)     │  normal | brute-force | server-errors
└────────┬────────────┘
         │ Kafka Topic: security-events
         ▼
┌─────────────────────┐
│   Apache Kafka      │  Message broker
│   localhost:9092    │  Key: ip_address (login events)
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│   Event Consumer    │  Python · Validates & routes events
│   (consumer.py)     │
└──┬──────┬───────┬───┘
   │      │       │
   ▼      ▼       ▼
┌──────┐┌───────┐┌──────────┐
│ HDFS ││Quaran-││ Detection│
│ Raw  ││ tine  ││ Engine   │
│Store ││       ││ (Rules)  │
└──────┘└───────┘└────┬─────┘
                      │
                      ▼
              ┌───────────────┐
              │  Alert Store  │
              └───────┬───────┘
                      │
                      ▼
              ┌───────────────┐
              │  FastAPI      │  REST API + health checks
              │  Backend      │
              └───────┬───────┘
                      │
                      ▼
              ┌───────────────┐
              │  Dashboard    │  Next.js · TypeScript
              │  (Vercel)     │  Tailwind CSS · Recharts
              └───────────────┘
```

## Technology Stack

| Layer | Technology | Version |
|-------|-----------|--------|
| Event Generation | Python | 3.12+ |
| Message Broker | Apache Kafka | 2.13-3.9.0 |
| Kafka Client | kafka-python | 3.0.10 |
| Historical Storage | Hadoop HDFS | 3.4.1 |
| Validation | Python + Pydantic | 2.13+ |
| Threat Detection | Python rule engine | Custom |
| Backend API | FastAPI + Uvicorn | 0.136+ |
| Frontend | Next.js + TypeScript | 14+ |
| Styling | Tailwind CSS | 3+ |
| Charts | Recharts | 2+ |
| Deployment | Vercel (dashboard) | - |

## Prerequisites

- Python 3.11+
- Apache Kafka (with Zookeeper)
- Hadoop HDFS (or local fallback mode for development)
- Node.js 18+
- Java 17+ (for Kafka and Hadoop)

### IMPORTANT: JAVA_HOME Configuration

This environment has Java 21 installed. Ensure JAVA_HOME is set correctly:

```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
```

Verify:
```bash
hadoop version
```

## Quick Start

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start Infrastructure
```bash
# Fix JAVA_HOME (required on this system)
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64

# Start HDFS
start-dfs.sh

# Start Zookeeper
zookeeper-server-start.sh -daemon $KAFKA_HOME/config/zookeeper.properties

# Start Kafka
kafka-server-start.sh -daemon $KAFKA_HOME/config/server.properties

# Create topic (if not exists)
kafka-topics.sh --create --topic security-events --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 --if-not-exists
```

### 3. Start the Consumer
```bash
python -m consumer.consumer
```

### 4. Start the API
```bash
python -m api.main
```

### 5. Start the Dashboard
```bash
cd dashboard
npm install
npm run dev
```

### 6. Start the Producer
```bash
# Normal traffic (1 event/sec)
python -m producer.producer --mode normal --rate 2

# Simulate brute-force attack
python -m producer.producer --mode brute-force

# Simulate server errors
python -m producer.producer --mode server-errors
```

## Kafka Configuration

| Setting | Value |
|---------|-------|
| Broker | `localhost:9092` |
| Zookeeper | `localhost:2181` |
| Topic | `security-events` |
| Consumer Group | `security-consumers` |
| Message Key | `ip_address` (for login events) |

> **Why use IP address as a Kafka key?** Using the IP address as a Kafka key helps keep events from the same IP ordered within a Kafka partition. This is essential for the brute-force detection rule, which needs to count failed logins from the same IP within a time window.

## Storage Modes

### HDFS Mode (Production/Lab)
When Hadoop HDFS is available, events are stored in HDFS with the following layout:
```
/cybersec/
├── raw/
│   └── event_date=YYYY-MM-DD/
│       └── event_type=<type>/
│           └── events.jsonl
├── quarantine/
│   └── event_date=YYYY-MM-DD/
│       └── invalid_events.jsonl
└── alerts/
    └── event_date=YYYY-MM-DD/
        └── alerts.jsonl
```

### Local Mode (Development/Demo)
When HDFS is not available, events are stored locally in `data/` with the same partitioned structure. The dashboard displays "Demo / Local Storage Mode" when running in this mode.

## Event Schema (v1.0)

See full schema: `docs/event-schema.json`

Required fields:
```json
{
  "event_id": "string UUID",
  "timestamp": "ISO-8601 UTC",
  "event_type": "login_success | login_failure | network_activity | server_error | suspicious_behavior",
  "severity": "info | warning | high | critical",
  "source": "auth-service | web-app | vpn-gateway | server-monitor | network-sensor",
  "user_id": "synthetic user ID or null",
  "ip_address": "synthetic private IPv4",
  "device_id": "synthetic device ID",
  "message": "human-readable description",
  "schema_version": "1.0"
}
```

## Threat Detection Rules

| Rule | Trigger | Alert Type | Severity |
|------|---------|------------|----------|
| Brute-force login | ≥5 `login_failure` from same IP in 60s | `brute_force` | critical |
| Repeated critical errors | ≥3 critical `server_error` from same source in 5min | `repeated_critical_errors` | high |
| Unusual event rate | Abnormally high events from one device in short window | `unusual_event_rate` | warning |

All detection is rule-based and explainable. No ML is used in v1.0.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Pipeline and storage health status |
| GET | `/api/events?limit=100` | Recent events |
| GET | `/api/alerts?limit=50` | Recent alerts |
| GET | `/api/metrics` | Aggregate pipeline metrics |
| GET | `/api/top-suspicious-ips` | IPs with most suspicious activity |
| POST | `/api/demo/normal-traffic` | Start normal event generation |
| POST | `/api/demo/brute-force` | Start brute-force simulation |

## Project Structure

```
cybersecurity-data-pipeline/
├── README.md
├── .gitignore
├── .env.example
├── requirements.txt
├── producer/
│   ├── __init__.py
│   ├── producer.py
│   ├── event_generator.py
│   └── schema.py
├── consumer/
│   ├── __init__.py
│   ├── consumer.py
│   ├── validator.py
│   ├── quarantine.py
│   ├── storage.py
│   └── metrics.py
├── detectors/
│   ├── __init__.py
│   └── rules.py
├── api/
│   ├── __init__.py
│   ├── main.py
│   └── models.py
├── dashboard/
│   └── (Next.js application)
├── tests/
│   ├── test_validator.py
│   ├── test_detectors.py
│   ├── test_storage.py
│   └── test_api.py
└── docs/
    ├── audit-report.md
    ├── architecture.md
    ├── event-schema.json
    ├── demo-runbook.md
    └── troubleshooting.md
```

## Environment Variables

See `.env.example` for all configurable settings.

| Variable | Default | Description |
|----------|---------|-------------|
| `KAFKA_BROKER` | `localhost:9092` | Kafka bootstrap server |
| `KAFKA_TOPIC` | `security-events` | Kafka topic name |
| `KAFKA_GROUP_ID` | `security-consumers` | Consumer group ID |
| `STORAGE_MODE` | `local` | `local` or `hdfs` |
| `HDFS_BASE_PATH` | `/cybersec` | HDFS base directory |
| `LOCAL_DATA_PATH` | `./data` | Local storage directory |
| `API_HOST` | `0.0.0.0` | API server host |
| `API_PORT` | `8000` | API server port |
| `BRUTE_FORCE_THRESHOLD` | `5` | Failed logins to trigger alert |
| `BRUTE_FORCE_WINDOW` | `60` | Time window in seconds |
| `CRITICAL_ERROR_THRESHOLD` | `3` | Critical errors to trigger alert |
| `CRITICAL_ERROR_WINDOW` | `300` | Time window in seconds |
| `EVENT_RATE_THRESHOLD` | `20` | Events per window to trigger alert |
| `EVENT_RATE_WINDOW` | `30` | Time window in seconds |

## Safety and Scope

- All events are **synthetic** — no real attack tools, malware, or exploits
- All user IDs, IP addresses, and device IDs are **fabricated**
- No real credentials, API keys, or personal data
- Kafka and HDFS are never exposed to browsers
- Invalid events are **quarantined**, never silently discarded

## License

Educational project — INSA Lyon Big Data Engineering course.
