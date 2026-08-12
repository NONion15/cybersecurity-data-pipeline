# Phase 0 — Audit Report

**Date:** 2026-08-12  
**Auditor:** Lead Engineer  
**Repository:** https://github.com/rcodes-ix/cybersecurity-data-pipeline.git  
**Commit (HEAD):** `2a94f75` — "Update producer event"

---

## 1. Existing Repository Tree

```
cybersecurity-data-pipeline/
├── .git/
├── .gitignore              (160 bytes, 19 lines)
├── producer/
│   └── producer.py         (7419 bytes, 323 lines)
└── consumer/
    └── consumer.py         (5943 bytes, 221 lines)
```

**Missing files (not present in repository):**
- No `README.md`
- No `requirements.txt`
- No `.env` or `.env.example`
- No `__init__.py` in any directory
- No `docker-compose.yml`
- No `docs/` directory
- No `tests/` directory
- No dashboard
- No API
- No detection/alerting logic

---

## 2. Git History (3 commits, all on `main`)

| # | Hash      | Message                          | Changes                       |
|---|-----------|----------------------------------|-------------------------------|
| 1 | `f766e64` | Initial cybersecurity Kafka HDFS pipeline | Created `.gitignore`, `producer/producer.py`, `consumer/consumer.py` |
| 2 | `2f45545` | Update device ID handling        | Producer: added `devices` list and `device_id` field |
| 3 | `2a94f75` | Update producer event            | Producer: renamed fields to match project schema, added `suspicious_behavior` type, changed to UTC timestamps, removed non-schema fields |

**Evolution summary:**
- Commit 1 used fields: `username`, `source_ip`, `destination_ip`, `protocol`, `action`, `status`, event types `successful_login` / `failed_login`
- Commit 2 added device IDs
- Commit 3 refactored to match the project PDF schema: `event_id`, `timestamp`, `event_type`, `severity`, `source`, `user_id`, `ip_address`, `device_id`, `message`

---

## 3. Detailed File Analysis

### 3.1 `.gitignore`

```
__pycache__/
*.pyc
myenv/
venv/
.env
*.json          ← PROBLEM: blocks all JSON files including event-schema.json
*.tmp
.vscode/
.idea/
```

**Issues found:**
- `*.json` will block committing `docs/event-schema.json`, `package.json`, `tsconfig.json`, and any JSON config files
- Missing: `*.log`, `node_modules/`, `data/`, `*.jsonl`, `*.csv`, `*.parquet`, `.next/`, `dist/`, `__pycache__/` (partially covered)

### 3.2 `producer/producer.py` — VERIFIED LINE-BY-LINE

**What it does:**
1. Creates a `KafkaProducer` connected to `localhost:9092`
2. Defines synthetic data pools: 4 users, 5 event types, 5 sources, 5 device IDs
3. Runs an infinite `while True` loop generating one random security event per second
4. Each event has the 9 required schema fields
5. Sends each event to Kafka topic `security-events`
6. Prints each sent event to stdout

**Verified working behavior:**
- Event schema matches project requirements (all 9 fields present)
- UTC timestamps via `datetime.now(timezone.utc)` with ISO-8601 format ending in `Z`
- Synthetic IP addresses in `192.168.1.x` range (private range, safe)
- Synthetic user IDs (`user_001` through `user_004`, not real names)
- Sequential event IDs: `EVT-000001`, `EVT-000002`, etc.
- Severity logic per event type is reasonable
- All 5 required event types covered: `login_success`, `login_failure`, `network_activity`, `server_error`, `suspicious_behavior`
- Comments are thorough and educational

**Issues found:**

| # | Issue | Severity | Detail |
|---|-------|----------|--------|
| P1 | Hardcoded broker address | Medium | `localhost:9092` — not configurable via env var |
| P2 | Hardcoded topic name | Medium | `"security-events"` — not configurable |
| P3 | No Kafka message key | Medium | `producer.send(topic, event)` — no `key=` parameter, events distributed round-robin across partitions |
| P4 | No `schema_version` field | Low | Missing from events |
| P5 | Sequential event IDs not UUIDs | Low | `EVT-000001` format; deterministic and unique within a single run but not globally unique across restarts |
| P6 | Event counter resets on restart | Low | `event_counter = 1` is a module-level variable, resets every run |
| P7 | No error handling | Medium | No try/except around `producer.send()` — crash on Kafka unavailability |
| P8 | No graceful shutdown | Low | No signal handler; Ctrl+C will leave `producer.flush()` uncalled |
| P9 | Source values don't match spec | Medium | Uses `web_server`, `database_server`, `firewall`, etc. Spec requires `auth-service`, `web-app`, `vpn-gateway`, `server-monitor`, `network-sensor` |
| P10 | No command-line arguments | Medium | Cannot switch modes (normal/brute-force/server-errors) |
| P11 | No `__init__.py` | Low | Cannot run as `python -m producer.producer` |
| P12 | Infinite loop at 1 event/sec | Low | No configurable rate or stop condition |
| P13 | `producer.flush()` never called | Low | Events may remain in internal buffer if program crashes |

**Dependencies:**
- `kafka-python` (package `kafka`) — **verified installed: version 3.0.10**
- Python stdlib: `json`, `random`, `time`, `datetime`

### 3.3 `consumer/consumer.py` — VERIFIED LINE-BY-LINE

**What it does:**
1. Creates a `KafkaConsumer` subscribed to `security-events` topic
2. Consumer group: `security-consumers`, offset reset: `earliest`
3. Buffers events in memory (list)
4. Every 10 events: writes batch to `/tmp/security_batch_{timestamp}.json`, uploads to HDFS at `/security-data/security_batch_{timestamp}.json` via `hdfs dfs -put`, deletes temp file
5. **At module load**: runs `hdfs dfs -mkdir -p /security-data` (line 83-92) — this executes immediately on import

**Verified behavior:**
- Correct Kafka consumer config
- Batch buffering (10 events per batch)
- JSON serialization of batches
- HDFS directory creation at startup
- HDFS upload via subprocess

**Issues found:**

| # | Issue | Severity | Detail |
|---|-------|----------|--------|
| C1 | HDFS command at import time | **Critical** | Line 83-92: `subprocess.run(["hdfs", "dfs", "-mkdir"...], check=True)` runs at import time. If HDFS is unavailable, the **entire script crashes before any Kafka consumption**. No fallback. |
| C2 | Hardcoded broker address | Medium | `localhost:9092` |
| C3 | Hardcoded topic name | Medium | `"security-events"` |
| C4 | No event validation | **High** | Events are appended to buffer without any validation. Malformed/invalid events pass through silently. |
| C5 | No quarantine logic | **High** | Invalid events are not separated or logged |
| C6 | No threat detection | High | No alerting rules implemented |
| C7 | No error handling on HDFS upload | **High** | `subprocess.run(..., check=True)` will crash on HDFS failure; no retry, no fallback |
| C8 | Writes JSON arrays, not JSONL | Low | Uses `json.dump(buffer, file, indent=4)` — produces a JSON array, not JSON Lines format |
| C9 | No date/type partitioning | Medium | All batches go to flat `/security-data/` directory |
| C10 | Timestamp collision possible | Low | `int(time.time())` for filename — two batches in the same second overwrite |
| C11 | No `__init__.py` | Low | Cannot run as `python -m consumer.consumer` |
| C12 | No graceful shutdown | Low | No signal handler; buffered events lost on Ctrl+C |
| C13 | No logging module | Low | Uses only `print()` |
| C14 | Temp files in `/tmp` | Low | Could conflict with other users on shared system |
| C15 | No local fallback mode | Medium | Only HDFS storage; no development mode |
| C16 | auto_commit is default (True) | Info | Commits offsets automatically — acceptable for demo but should be documented |

---

## 4. Infrastructure Environment — VERIFIED

### 4.1 Python

| Component | Status | Detail |
|-----------|--------|--------|
| Python version | Installed | `3.12.3` |
| kafka-python | Installed | `3.0.10` |
| FastAPI | Installed | `0.136.3` |
| uvicorn | Installed | `0.49.0` |
| pydantic | Installed | `2.13.4` |
| websockets | Installed | `15.0.1` |

### 4.2 Node.js

| Component | Status | Detail |
|-----------|--------|--------|
| Node.js | Installed | `v24.18.1` |
| npm | Installed | `12.0.2` |
| npx | Installed | `12.0.2` |

### 4.3 Java

| Component | Status | Detail |
|-----------|--------|--------|
| Java runtime | Installed | OpenJDK `21.0.11` |
| JAVA_HOME | **MISCONFIGURED** | Points to `/usr/lib/jvm/java-11-openjdk-amd64` which **does not exist**. Only Java 17 and 21 are installed at `/usr/lib/jvm/java-21-openjdk-amd64` |

**CAUTION:** `JAVA_HOME` is set to a non-existent path in `.bashrc` (duplicated 5 times). This causes `hadoop version` to fail with: `ERROR: JAVA_HOME /usr/lib/jvm/java-11-openjdk-amd64 does not exist.` This is a **blocker** for both Hadoop and Kafka (which uses Zookeeper with Java).

### 4.4 Kafka

| Component | Status | Detail |
|-----------|--------|--------|
| Kafka installation | Present | `~/bigdata-project/kafka` (Kafka 2.13-3.9.0) |
| Kafka broker | **Not running** | No Kafka JVM process found (`jps` shows only `Jps`) |
| Kafka config | Verified | `localhost:9092`, Zookeeper at `localhost:2181`, 1 partition, logs at `/tmp/kafka-logs` |
| Kafka scripts | Available | `kafka-server-start.sh`, `kafka-console-consumer.sh`, etc. all present in PATH |

### 4.5 Hadoop/HDFS

| Component | Status | Detail |
|-----------|--------|--------|
| Hadoop installation | Present | `~/bigdata-project/hadoop` (Hadoop 3.4.1) |
| HDFS NameNode | **Not running** | No NameNode JVM process found |
| HDFS DataNode | **Not running** | No DataNode JVM process found |
| HDFS config | Verified | `fs.defaultFS = hdfs://localhost:9000` |
| HDFS data dir | Present | `~/bigdata-project/hadoopdata/` with `namenode/` and `datanode/` |

### 4.6 Related Files Found Outside Repository

| File | Purpose |
|------|---------|
| `~/bigdata-project/kafka_to_hdfs.py` | Earlier prototype: Kafka consumer for `quickstart-events` topic to HDFS at `/user/nahomgirma_student/output/`, batch size 5 |
| `~/bigdata-project/batch_1.txt` | Previous test output |
| `~/bigdata-project/kafka.log` | Kafka log file |
| `~/bigdata-project/zk.log` | Zookeeper log file |

---

## 5. Secrets Scan

| Check | Result |
|-------|--------|
| Hardcoded passwords | None found |
| API keys | None found |
| Tokens | None found |
| Real personal data | None found (users are `user_001`-`user_004`) |
| Real IP addresses | None found (uses `192.168.1.x` private range) |
| `.env` file in repo | Not present (and `.gitignore` excludes it) |
| Credentials in code | None found |

---

## 6. Blocker Summary

### Critical Blockers (must fix before any demo)

| # | Blocker | Impact | Resolution |
|---|---------|--------|------------|
| B1 | `JAVA_HOME` points to non-existent Java 11 | Hadoop and Kafka cannot start | Set `JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64` before starting services |
| B2 | Kafka broker is not running | Producer and consumer cannot connect | Start Zookeeper then Kafka with corrected JAVA_HOME |
| B3 | HDFS is not running | Consumer crashes at startup (line 83) | Start HDFS with corrected JAVA_HOME, OR implement local fallback first |
| B4 | Consumer has no local fallback | Cannot develop/test without HDFS | Implement local filesystem fallback mode |

### High-Priority Issues (must fix for project completeness)

| # | Issue | Component |
|---|-------|-----------|
| H1 | No event validation in consumer | consumer |
| H2 | No quarantine logic | consumer |
| H3 | No threat detection rules | detectors |
| H4 | No API layer | api |
| H5 | No dashboard | dashboard |
| H6 | No `requirements.txt` | project |
| H7 | No `README.md` | project |
| H8 | `.gitignore` blocks all JSON files | project |
| H9 | Source values don't match spec | producer |
| H10 | No Kafka message key used | producer |

---

## 7. What Already Works (Verified Facts)

1. **Producer event schema** — all 9 required fields are present and correctly named
2. **Producer event types** — all 5 types match the spec
3. **Producer severity logic** — severity is context-dependent per event type
4. **Producer UTC timestamps** — correctly uses `timezone.utc` with ISO-8601 `Z` suffix
5. **Producer synthetic data** — users, IPs, devices are all synthetic
6. **Producer Kafka integration** — correct `KafkaProducer` usage with JSON serialization
7. **Consumer Kafka integration** — correct `KafkaConsumer` with JSON deserialization
8. **Consumer batch buffering** — collects 10 events before writing
9. **Consumer HDFS upload** — correct `hdfs dfs -put` command sequence
10. **Code comments** — thorough, educational, appropriate for student project
11. **kafka-python library** — installed and importable (v3.0.10)
12. **All required Python packages** — FastAPI, uvicorn, pydantic, websockets pre-installed
13. **Node.js** — v24 with npm/npx available for dashboard

## 8. What Does Not Work (Verified Facts)

1. **Nothing can run** — Kafka and HDFS are down due to JAVA_HOME misconfiguration
2. **Consumer crashes at import** — HDFS mkdir at module level fails when HDFS is unavailable
3. **No validation** — malformed events pass through silently
4. **No quarantine** — invalid events are lost
5. **No detection** — no alerting rules exist
6. **No API** — no way to serve data to a frontend
7. **No dashboard** — no frontend exists
8. **No tests** — no test files exist
9. **No documentation** — no README, no architecture docs

## 9. Assumptions Made by Existing Code

| Assumption | Validity |
|------------|----------|
| Kafka is running at `localhost:9092` | Valid for this environment, but not running |
| HDFS is running and accessible via `hdfs` CLI | Valid for this environment, but not running |
| Consumer can write to `/tmp/` | Valid |
| HDFS directory `/security-data/` can be created | Valid when HDFS is running |
| Single-node Kafka (1 broker, 1 partition) | Confirmed by config |
| Single-node HDFS (pseudo-distributed) | Confirmed by config |

---

## 10. Recommended Next Actions (Phase 1+)

### Immediate (before coding)
1. **Fix JAVA_HOME** — export `JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64` and verify Hadoop/Kafka can start
2. **Start services** — Zookeeper then Kafka then HDFS (in order)
3. **Test existing producer** — verify it can send events to Kafka
4. **Test existing consumer** — verify it can receive and store events

### Phase 1 — Documentation and Contracts
1. Create `README.md` with setup instructions including JAVA_HOME fix
2. Create `docs/architecture.md` with diagrams
3. Create `docs/event-schema.json`
4. Create `.env.example`
5. Fix `.gitignore` to not block all JSON (use specific paths instead)
6. Add `requirements.txt`

### Phase 2 — Stabilize Producer
1. Add environment variable configuration (broker, topic, rate)
2. Add Kafka message key (`ip_address` for login events)
3. Fix source values to match spec
4. Add `schema_version` field
5. Add command-line arguments for mode switching
6. Add error handling and graceful shutdown
7. Add `__init__.py`

### Phase 3 — Stabilize Consumer
1. Move HDFS mkdir out of module-level scope
2. Add local filesystem fallback mode
3. Add `validator.py` for event validation
4. Add `quarantine.py` for invalid event handling
5. Add date/type partitioned storage
6. Switch from JSON arrays to JSONL format
7. Add error handling and structured logging

### Phases 4-8
Proceed as specified in the project requirements.

---

## 11. Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Kafka/HDFS won't start even after JAVA_HOME fix | Low | High | Implement local-only fallback mode that works without Kafka/HDFS |
| kafka-python 3.0.10 compatibility issues | Low | Medium | Library is stable; pin version in requirements.txt |
| Shared system resource conflicts | Medium | Low | Use unique topic names, consumer groups, and file paths |
| Demo environment differs from development | Medium | High | Document exact startup sequence; provide fallback demo mode |
| JAVA_HOME gets reverted by .bashrc | Medium | Medium | Document the fix prominently; consider a startup script |

---

## 12. Summary

The existing repository contains a **solid foundation** with two well-commented Python files that demonstrate understanding of Kafka producer/consumer patterns and HDFS integration. The code has been iterated on (3 commits) to align with the project schema specification.

**The code is structurally sound but operationally non-functional** due to:
1. Infrastructure not running (JAVA_HOME misconfiguration)
2. Missing resilience (no error handling, no fallback modes)
3. Missing project components (validation, detection, API, dashboard, docs, tests)

**No code needs to be discarded.** Both `producer.py` and `consumer.py` contain correct logic that should be preserved and extended. The refactoring path is clear: keep the working core, wrap it in proper error handling, add configurability, and build the missing layers on top.

---

*End of Phase 0 Audit Report*
