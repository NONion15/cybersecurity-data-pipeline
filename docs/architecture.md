# Architecture Document

## Real-Time Cyber Threat Intelligence Pipeline — Architecture

**Version:** 1.0  
**Date:** 2026-08-12

---

## 1. System Overview

This platform is an educational prototype that simulates cybersecurity events, streams them through Apache Kafka, validates and processes them using Python, stores historical data in Hadoop HDFS (with a local filesystem fallback for development), generates explainable rule-based alerts, and exposes results through a REST API and live monitoring dashboard.

## 2. Architecture Diagram (Mermaid)

```mermaid
flowchart TD
    subgraph Producer["Event Producer"]
        PG["Event Generator"] --> PS["Schema Validator"]
        PS --> PK["Kafka Producer"]
    end

    subgraph Kafka["Apache Kafka"]
        KT["Topic: security-events"]
    end

    PK --> KT

    subgraph Consumer["Event Consumer"]
        KC["Kafka Consumer"] --> V["Validator"]
        V -->|Valid| SP["Storage Processor"]
        V -->|Invalid| Q["Quarantine Handler"]
        SP --> DE["Detection Engine"]
    end

    KT --> KC

    subgraph Storage["Storage Layer"]
        HDFS["HDFS / Local Fallback"]
        RS["Raw Events"]
        QS["Quarantine Store"]
        AS["Alert Store"]
        HDFS --> RS
        HDFS --> QS
        HDFS --> AS
    end

    SP --> RS
    Q --> QS
    DE --> AS

    subgraph API["Backend API"]
        FA["FastAPI Server"]
        FA -->|reads| RS
        FA -->|reads| QS
        FA -->|reads| AS
    end

    subgraph Dashboard["Frontend Dashboard"]
        NX["Next.js App"]
        NX -->|HTTP/polling| FA
    end
```

## 3. Component Details

### 3.1 Event Producer (`producer/`)

**Purpose:** Generate synthetic cybersecurity events and publish them to Kafka.

| Aspect | Detail |
|--------|--------|
| Language | Python 3.12+ |
| Kafka client | kafka-python 3.0.10 |
| Topic | `security-events` |
| Message key | `ip_address` for login-related events |
| Modes | `normal`, `brute-force`, `server-errors` |
| Rate | Configurable via `--rate` flag (default: 2 events/sec) |

**Event flow:**
1. Generate random event fields from synthetic data pools
2. Determine severity based on event type
3. Create human-readable message
4. Add UTC ISO-8601 timestamp and UUID
5. Serialize to JSON and send to Kafka

### 3.2 Apache Kafka

**Purpose:** Reliable, ordered event streaming between producer and consumer.

| Setting | Value |
|---------|-------|
| Broker | `localhost:9092` |
| Zookeeper | `localhost:2181` |
| Topic | `security-events` |
| Partitions | 3 (recommended) |
| Replication factor | 1 (single-node) |
| Consumer group | `security-consumers` |
| Offset reset | `earliest` |

**Key strategy:** The `ip_address` field is used as the Kafka message key for login events. This ensures all events from the same IP address are routed to the same partition, maintaining ordering for the brute-force detection rule.

### 3.3 Event Consumer (`consumer/`)

**Purpose:** Consume events from Kafka, validate, route, detect threats, and persist.

**Processing pipeline per event:**

```
Kafka message received
    │
    ▼
JSON deserialization
    │
    ▼
Schema validation (validator.py)
    │
    ├── INVALID → Quarantine with reason (quarantine.py)
    │
    ▼
Valid event buffered
    │
    ▼
Detection engine evaluation (detectors/rules.py)
    │
    ├── Alert triggered → Alert stored
    │
    ▼
Batch write to storage (storage.py)
```

### 3.4 Validation Rules (`consumer/validator.py`)

| Field | Rule |
|-------|------|
| `event_id` | Required, non-empty string |
| `timestamp` | Required, valid ISO-8601 UTC |
| `event_type` | Required, one of 5 allowed values |
| `severity` | Required, one of: `info`, `warning`, `high`, `critical` |
| `source` | Required, one of 5 allowed values |
| `user_id` | Optional, string or null |
| `ip_address` | Required, valid IPv4 format |
| `device_id` | Required, non-empty string |
| `message` | Required, non-empty string |

### 3.5 Detection Engine (`detectors/rules.py`)

**Rule 1 — Brute-force login detection:**
- Trigger: ≥5 `login_failure` events from same `ip_address` within 60 seconds
- Alert type: `brute_force`
- Severity: `critical`
- Deduplication: One alert per IP per detection window

**Rule 2 — Repeated critical server errors:**
- Trigger: ≥3 `server_error` events with `severity: critical` from same `source` within 5 minutes
- Alert type: `repeated_critical_errors`
- Severity: `high`

**Rule 3 — Unusual event rate:**
- Trigger: One `device_id` generates ≥N events within a short window
- Alert type: `unusual_event_rate`
- Severity: `warning`
- Thresholds configurable via environment variables

### 3.6 Storage Layer (`consumer/storage.py`)

**Dual-mode storage:**

| Mode | Backend | Trigger |
|------|---------|--------|
| `hdfs` | Hadoop HDFS via CLI subprocess | `STORAGE_MODE=hdfs` |
| `local` | Local filesystem (`data/`) | `STORAGE_MODE=local` (default) |

**Directory layout (both modes):**
```
{base_path}/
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

**Write strategy:**
- Events buffered in memory
- Batch writes at configurable intervals
- JSON Lines format (one JSON object per line)
- Appends to existing files (no data loss on restart)

### 3.7 Backend API (`api/`)

| Aspect | Detail |
|--------|--------|
| Framework | FastAPI 0.136+ |
| Server | Uvicorn 0.49+ |
| Host | `0.0.0.0:8000` |
| CORS | Configured for Vercel + localhost |
| Response format | JSON with Pydantic models |

### 3.8 Dashboard (`dashboard/`)

| Aspect | Detail |
|--------|--------|
| Framework | Next.js with TypeScript |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Data refresh | Polling every 3 seconds |
| Deployment | Vercel-ready |
| Theme | Dark SOC/threat-intelligence style |

## 4. Data Flow Summary

```mermaid
sequenceDiagram
    participant P as Producer
    participant K as Kafka
    participant C as Consumer
    participant V as Validator
    participant D as Detector
    participant S as Storage
    participant A as API
    participant UI as Dashboard

    P->>K: Send event (JSON)
    K->>C: Deliver event
    C->>V: Validate event
    alt Valid event
        V->>S: Store in raw/
        V->>D: Evaluate rules
        alt Alert triggered
            D->>S: Store alert
        end
    else Invalid event
        V->>S: Store in quarantine/
    end
    UI->>A: GET /api/events
    A->>S: Read from storage
    S-->>A: Return events
    A-->>UI: JSON response
```

## 5. Deployment Topology

### Development (single machine)
```
┌────────────────────────────────────────────┐
│                 Local Machine              │
│                                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ Producer │  │ Consumer │  │ FastAPI  │  │
│  │ Python   │  │ Python   │  │ Python   │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  │
│       │             │             │        │
│  ┌────▼─────────────▼─────┐  ┌────▼─────┐  │
│  │    Apache Kafka        │  │ data/    │  │
│  │    localhost:9092      │  │ (local)  │  │
│  └────────────────────────┘  └──────────┘  │
└────────────────────────────────────────────┘
                    │
        ┌───────────▼───────────┐
        │   Vercel (optional)   │
        │   Dashboard deploy    │
        └───────────────────────┘
```

### Lab Environment (with HDFS)
Same as above but with HDFS NameNode + DataNode running and `STORAGE_MODE=hdfs`.

## 6. Security Boundaries

```
┌─────────────────────────────────────────────────┐
│              BACKEND (private network)           │
│  Kafka · HDFS · Consumer · Storage files         │
│  ❌ Never exposed to browsers                    │
├─────────────────────────────────────────────────┤
│              API LAYER (controlled access)        │
│  FastAPI with CORS · read-only endpoints         │
│  No credentials returned · No direct Kafka/HDFS  │
├─────────────────────────────────────────────────┤
│              FRONTEND (public)                    │
│  Dashboard · Static Next.js on Vercel            │
│  Communicates only via API endpoints             │
└─────────────────────────────────────────────────┘
```
