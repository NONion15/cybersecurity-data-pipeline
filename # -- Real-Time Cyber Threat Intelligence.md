# -- Real-Time Cyber Threat Intelligence Pipeline Team Implementation Plan 

### Team Project Plan 

### August 2026 

## **Contents** 

|**Real-Time Cyber Threat Intelligence Pipeline**|**1**|
|---|---|
|Project Context . . . . . . . . . . . . . . . . . . . . . . . . . . . . .|. . . . . . . . . . . . .<br>1|
|1. Key Concepts<br>. . . . . . . . . . . . . . . . . . . . . . . . . . . .|. . . . . . . . . . . . .<br>2|
|2. Team Structure & Track Ownership<br>. . . . . . . . . . . . . . . . .|. . . . . . . . . . . . .<br>3|
|3. Phase-by-Phase Plan . . . . . . . . . . . . . . . . . . . . . . . . .|. . . . . . . . . . . . .<br>4|
|4. Defnition of Done . . . . . . . . . . . . . . . . . . . . . . . . . .|. . . . . . . . . . . . .<br>11|
|5. Suggested Final Repository Structure . . . . . . . . . . . . . . . .|. . . . . . . . . . . . .<br>12|
|6. What Not to Claim . . . . . . . . . . . . . . . . . . . . . . . . . .|. . . . . . . . . . . . .<br>13|



## **Real-Time Cyber Threat Intelligence Pipeline** 

#### **Team Implementation Plan — 5-Person Team** 

### **Project Context** 

**Repository:** rcodes-ix/cybersecurity-data-pipeline 

**Current state:** One main branch (unprotected), two commits, no open issues, no pull requests. Visible files are producer/producer.py, consumer/consumer.py, and .gitignore. There is no frontend, README, Docker Compose file, test suite, CI/CD workflow, or issue plan yet. The producer and consumer should be treated as an unverified foundation, not a working pipeline, until Phase 1 confirms otherwise. 

#### **Target architecture:** 

Security event sources | v Event producer / simulator | v Apache Kafka | v Consumer / \ v v HDFS storage Rule-based detection | v Backend API 

1 

| v Vercel dashboard 

**Scope guardrail:** this is a student-project scope, not an enterprise SIEM. No machine learning, no Spark, no Airflow, no microservice sprawl in this phase of work. Everything below stays inside: Python producer, one Kafka topic, Python consumer with validation, HDFS (or HDFS-compatible) storage, a simple rule engine, a small backend API, and a small dashboard — all fed by **synthetic** events only. No real credentials, real personal data, real IP addresses belonging to real people, or real attack tooling anywhere in this project. 

### **1. Key Concepts** 

|Concept|What it means here|
|---|---|
|**Kafka topic**|A named event stream — this project uses one<br>topic, security-events, to keep the frst version<br>simple.|
|**Partition & key**|Kafka splits a topic into partitions for parallelism.<br>The **key** (here, ip_address) decides which<br>partition an event lands in, which keeps all events<br>from the same IP in order relative to each other —<br>important for the brute-force detection rule in<br>Phase 6.|
|**Consumer group**|A named group ID that lets multiple consumer<br>processes share the work of reading one topic<br>without double-processing the same message.<br>Even with one consumer instance, setting a group<br>name matters because it’s what Kafka uses to<br>track ofsets.|
|**Ofset**|Kafka’s bookmark of how far a given consumer<br>group has read in a partition. Committing an<br>ofset too early risks silently losing events if the<br>consumer crashes mid-processing; committing<br>too late risks reprocessing (duplicating) events on<br>restart. This project should pick one clear rule<br>and document it, not leave it accidental.|
|**Event schema / contract**|The one fxed shape every event must follow<br>(feld names, required vs. optional, allowed<br>values). This is built once in Phase 2 and frozen —<br>every other phase depends on producer and<br>iil|
||consumer agreeng on t exacty.|
|**Validate →quarantine →report**|The core reliability pattern for this pipeline: never<br>silently drop a bad event. Check every event<br>against the schema; valid events fow to normal<br>storage, invalid ones go to a separate<br>“quarantine” location tagged with _why_ they failed,<br>and the consumer always reports counts<br>(received / valid / invalid / processed) so failures<br>are visible, not hidden.|
|**HDFS partitioning**|Storing output under predictable folders like<br>date=2026-08-10/event_type=login_failure/<br>instead of one giant fle or one fle per event. This<br>keeps historical data queryable later and avoids<br>the classic “millions of tiny fles” performance<br>problem in distributed storage.|



2 

|Concept|What it means here|
|---|---|
|**Rule-based detection**|Deterministic if/then logic (e.g., 5+ failed logins<br>from one IP within 60 seconds →alert) instead of<br>machine learning. It’s explainable, testable, and<br>reliable enough for a live demo — ML is explicitly<br>future work, not something to build now.|
|**Backend API as a boundary**|The dashboard never talks to Kafka or HDFS<br>directly. It only calls a small backend API that you<br>control. This keeps credentials of the browser<br>and means the frontend and backend can be built<br>and tested independently.|
|**Polling vs. realtime push**|Polling (the dashboard asks the API every few<br>seconds) is simple and has few failure modes.<br>WebSockets/Server-Sent Events push updates<br>instantly but add reconnect-logic complexity.<br>Build polling frst; only add push-based delivery if<br>there’s time left over.|
|**Idempotency / duplicate handling**|What happens if the consumer crashes and<br>restarts — does it reprocess events it already<br>handled? This should be a deliberate,<br>documented decision (e.g., “duplicates are<br>possible and acceptable for this prototype, and<br>here’s why”), not something discovered live<br>during the demo.|



### **2. Team Structure & Track Ownership** 

Phases 1–2 are shared groundwork the whole team does together — every later track depends on the schema contract being settled first. Phases 3–9 split into five parallel tracks. Phases 10–12 pull the team back together because they exercise the full, integrated system. 

|Track|Owns|Phases|Depends on|
|---|---|---|---|
|**Whole team**|Audit + schema<br>contract|1, 2|—|
|**Track A — Producer**|Event simulation<br>(normal + attack<br>modes)|3|Phase 2 schema|
|**Track B — Consumer**|Kafka reading,<br>validation, quarantine|4|Phase 2 schema, Track<br>A’s live events to test<br>against|
|**Track C — Storage &**<br>**Detection**|HDFS writer, rule<br>engine|5, 6|Track B’s validated<br>event stream|
|**Track D — Backend**|API, realtime delivery|7, 9|Track C’s stored data<br>and alerts|
|**Track E — Frontend**|Dashboard|8|Track D’s API shape<br>(can start against a<br>mocked response<br>before D is fnished)|
|**Whole team**|Testing, docs,<br>deployment, rehearsal|10, 11, 12|Everything above|



**Suggested pacing (roughly 12–14 days):** 1–2 days for Phases 1–2 together; 4–6 days for the parallel Phases 3–9 (tracks run simultaneously, syncing daily since each track’s output feeds the next); 3–4 days for Phases 10–12 together, with at least one full day reserved purely for rehearsal, not new features. 

3 

**Daily sync recommendation:** a 10-minute daily check-in per track is enough to catch schema drift or a blocked dependency early — Track C can’t test detection without real validated events from Track B, and Track E can’t finish styling real data until Track D’s API is stable, so silent blockers compound quickly if they’re not surfaced daily. 

### **3. Phase-by-Phase Plan** 

#### **Phase 1 — Repository Audit** 

#### **Whole team — Day 1** 

**Objective.** Understand exactly what the existing producer.py and consumer.py actually do — line by line — before anyone changes a single line of code. Assumptions here cost far more later than a careful read now. 

**Files to inspect.** producer/producer.py, consumer/consumer.py, .gitignore, and any config or environment references inside either file. 

**Implementation tasks.** - Read both files in full and annotate, as a team, what each function does. - Identify the Kafka broker address and topic name(s) currently hardcoded or expected via environment variables. - Identify the current event structure/fields the producer actually sends (may differ from any informal description). - Check whether the consumer writes to HDFS at all, and if so, how and where. - Check for hardcoded credentials, IPs, or secrets — flag and remove any found, even placeholder-looking ones. - Check for existing error handling, logging, and Kafka offset-commit behavior. - Attempt to run both scripts locally (or in whatever environment is available) and record exact errors if they fail. - Note the Python version and any dependencies imported but not yet documented in a requirements file. 

**Dependencies.** None — this is the starting point for everything else. 

**Risks.** Assuming the code is more complete than it is; skipping the audit “to save time” and hitting the same undocumented bugs repeatedly across multiple tracks later. 

**Acceptance criteria.** - Every team member can explain both files without re-reading them. - A written audit note exists listing: what runs, what fails, what’s missing, and what’s hardcoded. - No code has been modified before this phase is marked complete. 

#### **Manual test commands.** 

python producer/producer.py python consumer/consumer.py 

**Expected output.** Either events flowing (if a local Kafka is available) or a clear, captured error message — both outcomes are useful audit findings. 

**Rollback / fallback plan.** Not applicable — this phase only observes, it doesn’t change anything, so there’s nothing to roll back. 

#### **Phase 2 — Event Schema Contract** 

#### **Whole team — Day 1–2** 

**Objective.** Freeze one event shape that producer, consumer, storage, detection, API, and dashboard all agree on, so no track has to guess or reverse-engineer another track’s output later. 

**Files to create.** docs/event-schema.json, plus a “Schema” section added to README.md. 

**Implementation tasks.** - Define required fields: event_id, timestamp, event_type, severity, source, user_id, ip_address, device_id, message. - Define allowed event_type values: login_success, login_failure, network_activity, server_error, suspicious_behavior. - Define allowed severity values: info, warning, high, critical. - Fix the timestamp format (ISO-8601 UTC, e.g. 2026-08-10T18:00:00Z) and the IP-address format expectation. - Decide whether any fields are optional, and what an “empty” value looks like if allowed. - Decide the Kafka partition key (ip_address) and document why. - Write one example valid event and one example invalid event (missing a required field) as reference fixtures. - Agree on a lightweight versioning approach (e.g., an 

4 

schema_version field or just a documented “v1” in the docs) so future schema changes don’t silently break older consumers. 

**Dependencies.** Phase 1’s audit findings (to avoid conflicting with whatever the existing code already assumes, where reasonable). 

**Risks.** Skipping this step and letting producer and consumer schemas drift apart mid-project — this is the single most disruptive mistake the team can make, since every downstream track depends on this contract. 

**Acceptance criteria.** - Producer and consumer reference the exact same field names and allowed values. - The example valid event passes a manual schema check; the example invalid event fails it with a clear reason. - The schema is committed to the repo and linked from the README before Phase 3–4 work begins. 

**Manual test commands.** None yet — this phase is a documentation and design deliverable, not runnable code. 

**Expected output.** docs/event-schema.json in the repo, referenced in README.md. 

**Rollback / fallback plan.** If the team disagrees on a field mid-project, changes must go through a quick team sync and a schema version bump — never a silent, undocumented change by one track. 

#### **Phase 3 — Producer Stabilization** **_(Track A)_** 

#### **Days 2–4** 

**Objective.** Generate believable synthetic events in both normal operation and a deliberate, repeatable attack pattern — the attack pattern is what the audience needs to visibly see trigger an alert during the demo. 

**Files.** producer/producer.py, new producer/event_generator.py, new producer/schemas.py (or reuse docs/event-schema.json for validation). 

**Implementation tasks.** - Refactor event creation into small, testable functions (one event type per function, or a shared function parameterized by type). - Generate valid UTC timestamps and unique event_ids (e.g., uuid4 or a counter + timestamp). - Generate realistic-looking but clearly synthetic IP addresses, usernames, and device IDs — never real personal data. - Implement --mode normal (a realistic mix of event types, mostly benign) and --mode brute-force (repeated login_failure events from the same synthetic IP within a short window). - Serialize events as JSON matching the Phase 2 schema exactly. - Send events to Kafka using the documented key (ip_address). - Add clear startup/shutdown logging (broker connected, topic, mode, rate). - Add a --rate flag to control eventsper-second, and environment variables for broker address and topic name so nothing is hardcoded. - Add a --dry-run flag that prints events to the console instead of sending them, useful when Kafka isn’t available locally. 

#### **Dependencies.** Phase 2 schema. 

**Risks.** Attack mode not being visually/behaviorally distinct enough from normal mode during a live demo; hardcoded broker addresses blocking teammates running locally. 

**Acceptance criteria.** - Both modes produce schema-valid JSON events. - Brute-force mode reliably produces 5+ login_failure events from one IP within 60 seconds. - No secrets or real personal data appear anywhere in the code or generated events. - Broker/topic can be changed via environment variables without editing source code. 

#### **Manual test commands.** 

python producer/producer.py --mode normal --rate 1 python producer/producer.py --mode brute-force --rate 2 python producer/producer.py --dry-run --mode brute-force 

**Expected output.** Console logs showing events being generated and sent; in --dry-run, the same events printed instead of sent. 

5 

**Rollback / fallback plan.** If Kafka connectivity is broken, --dry-run keeps Track A unblocked and lets Track B start testing against a captured sample file of dry-run output while the Kafka issue is resolved separately. 

#### **Phase 4 — Consumer Validation** **_(Track B)_** 

#### **Days 2–5** 

**Objective.** Reliably read every event from Kafka, validate it against the schema, and route it correctly — with the guiding rule that nothing is ever silently discarded. 

**Files.** consumer/consumer.py, new consumer/validator.py. 

**Implementation tasks.** - Add an explicit consumer group name (even for a single instance) so offset tracking is well-defined. - Decode Kafka message values safely, catching and logging malformed JSON rather than crashing. - Validate presence of all required fields from the Phase 2 schema. - Validate that event_type and severity values are within the allowed sets. - Validate the timestamp format. - Route valid events to the “processing” path and invalid events to a “quarantine” path, tagging each quarantined event with a specific failure reason (e.g., missing_ip_address, invalid_event_type, malformed_json). - Maintain running counters: received, valid, invalid, processed — and log a periodic summary. - Decide and document the offset-commit strategy (e.g., commit after successful processing, accepting the small risk of reprocessing on crash rather than the risk of silent data loss). 

**Dependencies.** Phase 2 schema; Track A’s producer running (in real or dry-run mode) to generate test events. 

**Risks.** Validation errors being caught but not logged with enough detail to debug; offset-commit timing chosen without documenting the trade-off, causing confusion later when duplicates or gaps appear. 

**Acceptance criteria.** - Running the consumer against a mixed batch of valid and deliberately broken events produces a clear summary, e.g.: 

Events received: 100 Valid events: 94 Quarantined events: 6 Validation errors: missing_ip_address: 3 invalid_event_type: 2 malformed_json: 1 

• No event is silently dropped without appearing in either the valid or quarantined count. 

#### **Manual test commands.** 

python consumer/consumer.py # in a second terminal: python producer/producer.py --mode normal 

**Expected output.** Periodic count summaries printed/logged as events flow in. 

**Rollback / fallback plan.** If validation logic gets complex quickly, ship required-field checks first (a clear, working baseline), then layer in allowed-value and format checks incrementally rather than blocking on a perfect validator. 

#### **Phase 5 — HDFS Storage** **_(Track C)_** 

#### **Days 4–6** 

**Objective.** Persist valid and quarantined events separately, in a layout that’s predictable and queryable later — not one giant file, and not one file per event. 

**Files.** New consumer/hdfs_writer.py. 

**Implementation tasks.** - Define a clear HDFS root path, e.g. /cybersec/. - Write valid events under /cybersec/raw/date=YYYY-MM-DD/event_type=<type>/. - Write quarantined events under 

6 

/cybersec/quarantine/date=YYYY-MM-DD/, including the failure reason in the record. - Buffer events in memory and flush in small batches (e.g., every N events or every few seconds) instead of writing one file per event. - Document the exact storage layout in architecture.md so anyone can find data without reading code. - Verify that files written can actually be listed and read back (not just written). - Decide and document what happens on consumer restart — does it append new batch files, or risk overwriting? Prefer new timestamped batch files over overwriting. 

**Dependencies.** Phase 4’s validated/quarantined event streams. 

**Risks.** Tiny-file explosion if batching isn’t implemented; a restart silently overwriting or losing prior data if file naming isn’t unique per batch. 

**Acceptance criteria.** - A valid event can be found and read back from /cybersec/raw/.... - A deliberately invalid event can be found under /cybersec/quarantine/... with its failure reason attached. - Restarting the consumer does not destroy previously written data. - The layout can be demoed live by listing a folder and showing its contents. 

#### **Manual test commands.** 

#### hdfs dfs -ls /cybersec/raw/ 

hdfs dfs -cat /cybersec/raw/date=2026-08-10/event_type=login_failure/* 

**Expected output.** Date/event-type-partitioned folders containing readable JSON or line-delimited JSON files. 

**Rollback / fallback plan.** If HDFS setup itself is unstable this early, write to a local partitioned folder structure using the identical path convention first, and swap in the real HDFS client once the interface and layout are proven — the writer function’s _interface_ shouldn’t need to change, only its backend. 

#### **Phase 6 — Rule-Based Detection** **_(Track C)_** 

#### **Days 5–7** 

**Objective.** Turn the stream of validated events into structured, explainable alerts — starting with the brute-force rule required for the demo. 

**Files.** New detectors/rules.py. 

**Implementation tasks.** - Implement the primary rule: 5 or more login_failure events from the same ip_address within a 60-second window triggers a brute-force alert. - Keep the rule’s time-window logic isolated and testable (a pure function taking a list of events and returning alerts, independent of Kafka/HDFS plumbing). - Design the alert object with: alert_id, alert_type, severity, ip_address, failed_attempts (or equivalent count), detected_at, and a human-readable message. - Add at least one additional simple rule if time allows (e.g., a repeated-critical-server_error threshold), but treat the brute-force rule as the non-negotiable minimum. - Make sure the rule doesn’t fire duplicate alerts for the same ongoing burst — decide a simple cooldown or dedup approach and document it. - Write the rule engine so it can be fed directly with a list of synthetic events for testing, without needing a live Kafka connection. 

**Dependencies.** Phase 4’s validated event stream (or a synthetic list of events shaped the same way, for testing). 

**Risks.** The rule firing too often (alert fatigue) or not firing reliably during the live demo due to a timing/window bug. 

**Acceptance criteria.** - Feeding exactly 5 failed-login events from one IP within 60 seconds produces exactly one alert. - Feeding 4 such events produces no alert (confirms the threshold is respected, not just “some” triggering). - The alert object contains every required field listed above. - Detection logic is deterministic — running the same input twice produces the same result. 

**Manual test commands.** A small test script or pytest case feeding synthetic failed-login events directly into the rule function (see Phase 10 for the formal test suite). 

**Expected output.** 

7 

{ "alert_id": "alert-1001", "alert_type": "brute_force", "severity": "critical", "ip_address": "192.168.1.10", "failed_attempts": 5, "detected_at": "2026-08-10T18:05:00Z", "message": "Possible brute-force login attack" } 

**Rollback / fallback plan.** If the time-window logic proves tricky under deadline pressure, ship a simpler count-based rule first (e.g., “5 failures total from this IP” without a strict rolling window) and layer in the 60-second window once the simpler version is verified working. 

#### **Phase 7 — Backend API** **_(Track D)_** 

#### **Days 5–7** 

**Objective.** Give the dashboard safe, read-only access to events, alerts, and metrics — without ever exposing Kafka or HDFS credentials to the browser. 

**Files.** New api/server.py. 

**Implementation tasks.** - Build GET /health returning a simple status check. - Build GET /api/events returning recent events (with a sensible limit, e.g. last 50). - Build GET /api/alerts returning recent alerts. - Build GET /api/metrics returning summary counts (events received, alerts created, failed logins, suspicious IP count). - Ensure every response is consistent, valid JSON, including when there’s no data yet (empty arrays, zeroed counts — not errors). - Include timestamps in UTC in every response for consistency with the event schema. - Explicitly confirm no Kafka broker address, HDFS path, or credential ever appears in any API response. - Add basic request logging so API issues are debuggable during rehearsal. 

**Dependencies.** Track C’s stored events and generated alerts (or a mocked data source while Track C finishes). 

**Risks.** The API becoming a pass-through that accidentally leaks internal configuration; frontend work blocking on backend readiness if endpoints aren’t stubbed early. 

- **Acceptance criteria.** - All four endpoints return valid JSON on a cold start with no data. /api/metrics reflects real counts once events are flowing. - No internal credentials or infrastructure details appear in any response body. 

#### **Manual test commands.** 

curl localhost:8000/health curl localhost:8000/api/metrics curl localhost:8000/api/events curl localhost:8000/api/alerts 

#### **Expected output.** 

{"status":"ok","events_received":120,"alerts_created":3} 

**Rollback / fallback plan.** Serve a small hardcoded sample JSON response behind each endpoint from day one, so Track E (frontend) is never blocked waiting on real data — swap in live data once Tracks B/C are stable. 

#### **Phase 8 — Dashboard** **_(Track E)_** 

#### **Days 5–8** 

**Objective.** Make the pipeline’s activity visible and legible to a non-technical audience during the presentation. 

8 

**Files.** New dashboard/ (Next.js or equivalent frontend framework). 

**Implementation tasks.** - Build an overview page showing: total events today, failed login count, critical alert count, suspicious IP count. - Add a recent-events table and a recent-alerts panel. - Add two simple charts: events by type, and events by severity. - Add a clear backend connection-status indicator (connected / disconnected / reconnecting). - Add a visible “demo mode” or “synthetic data” label so no one mistakes this for real production security data. - Design the empty state deliberately — the dashboard should look intentional, not broken, when the backend has no data yet. - Style critical alerts so they’re immediately, visually obvious (color/placement), since this is the moment the demo depends on. 

**Dependencies.** Track D’s API shape (can begin against mocked/fallback responses before the real API is finished, per Phase 7’s fallback plan). 

**Risks.** The whole dashboard breaking or showing a blank/broken page if the backend is offline, which is a real possibility during a live demo. 

**Acceptance criteria.** - Dashboard loads and displays a clear, intentional empty/disconnected state with the backend stopped. - Dashboard populates correctly with live or near-live data once the backend is running. - Critical alerts are visually unmistakable at a glance. - No infrastructure credentials are ever sent to or requested by the browser. 

**Manual test commands.** Load the dashboard with the API stopped, confirm the disconnected state; start the API and confirm it recovers without a manual page reload (once Phase 9 polling is in place). 

**Expected output.** A working overview page transitioning cleanly between “no backend” and “live data” states. 

**Rollback / fallback plan.** If real-data wiring isn’t finished in time, ship the dashboard against the Phase 7 mocked/sample endpoint responses — a visually complete dashboard on sample data is a stronger demo asset than a half-wired one on real data. 

#### **Phase 9 — Realtime Delivery** **_(Track D)_ Days 7–9** 

**Objective.** Show new events and alerts appearing on the dashboard without a manual page refresh — safely and without over-engineering. 

**Files.** dashboard/ (fetch logic), api/server.py. 

**Implementation tasks.** - Implement polling first: the dashboard calls /api/metrics, /api/events, and /api/alerts every few seconds. - Confirm the full producer →Kafka →consumer →storage →API →dashboard loop works end-to-end using polling before considering anything fancier. - Only if time remains: add WebSockets or Server-Sent Events for instant push updates. - Add clear “reconnecting” behavior on the dashboard if the API becomes temporarily unreachable, rather than a silent freeze. - Keep the backend, not the browser, responsible for all Kafka/HDFS access at every step of this phase. 

#### **Dependencies.** Phases 7 and 8 both functioning. 

**Risks.** Spending disproportionate time chasing WebSocket-based delivery and running out of time for Phase 10’s testing — this is a common, avoidable failure mode for student teams. 

**Acceptance criteria.** - New events and alerts appear on the dashboard within one polling interval of occurring, without a manual refresh. - The dashboard clearly shows a reconnecting/disconnected state if the API drops, and recovers automatically when it returns. - The system still functions (just less “live”) if realtime push delivery is never added. 

**Manual test commands.** Run the full pipeline live; watch the dashboard update; stop and restart the API mid-session to confirm reconnect behavior. 

**Expected output.** Live-updating counts, tables, and charts as the producer runs. 

**Rollback / fallback plan.** Polling alone is a complete, acceptable final answer for this project’s scope — treat WebSockets strictly as a stretch goal, not a requirement, if the schedule is tight. 

9 

#### **Phase 10 — Testing & Failure Handling Whole team — Days 9–11** 

**Objective.** Demonstrate that the system is reliable, not just that it looks good in a rehearsed happy path. 

**Files.** New tests/ directory: test_validator.py, test_detectors.py, test_producer.py. 

**Implementation tasks.** - Unit test: a valid event passes validation. - Unit test: malformed JSON is quarantined with the correct reason. - Unit test: a missing required field is rejected with the correct reason. - Unit test: an invalid event_type or severity value is rejected. - Unit test: the brute-force rule triggers at exactly the threshold and not below it. - Integration check: consumer restart behavior is understood and documented (does it reprocess, skip, or duplicate — and is that acceptable for this prototype?). - Manual check: what happens if Kafka is unavailable when the consumer starts — does it fail loudly and clearly, or hang silently? - Manual check: what happens if an HDFS write fails — is it logged? - Manual check: does the dashboard clearly show a backend failure rather than silently going stale? - Rehearse one controlled live failure for the presentation: stop the producer, show the dashboard go quiet, restart it, show events resume. 

**Dependencies.** Every earlier phase — this is where the whole system gets exercised together for the first time. 

**Risks.** Skipping this under time pressure and discovering integration bugs live, in front of evaluators, instead of during rehearsal. 

**Acceptance criteria.** - All listed unit tests pass via pytest. - The controlled producer-stop/restart failure demo behaves predictably and has been run at least twice successfully. - Every failure mode above has a documented, expected behavior — even if that behavior is “this isn’t handled gracefully yet,” that’s still better than an undocumented unknown. 

#### **Manual test commands.** 

pytest tests/ 

Then the live failure sequence: 

# stop producer -> observe dashboard go quiet 

# restart producer -> observe events resume 

**Expected output.** A green test run, plus a clean, repeatable stop/restart demo with an accompanying one-line explanation: _“A good pipeline should make its state and failures visible — silence is more dangerous than a clear error.”_ 

**Rollback / fallback plan.** If time is short, prioritize the validator and detector unit tests above all else — those are the pieces most likely to embarrass the team if broken live, and they’re also the fastest to write and run. 

#### **Phase 11 — Documentation** 

#### **Whole team — Days 10–12** 

**Objective.** Make the project understandable to an evaluator or a new teammate without anyone in the room to explain it live. 

**Files.** README.md, architecture.md, .env.example, requirements.txt. 

**Implementation tasks.** - Write a clear problem statement: security events are numerous and scattered; this project collects, streams, stores, and analyzes them. - Include the architecture diagram from this document (or an updated version reflecting what was actually built). - Include the finalized event schema (link to docs/event-schema.json). - List technologies used and why. - Write exact setup and run instructions, tested by someone who didn’t write the code. - Include example events (normal and attack) and the exact detection rule logic in plain language. - Document the HDFS storage layout. - Write an honest **known limitations** section (no ML yet, prototype-scale only, offset/duplicate handling 

10 

caveats, etc.). - Write a **future improvements** section (Spark analytics, ML-based detection, schema registry, authentication, etc.) — framed explicitly as _not yet built_ . - Add a short data-stewardship note confirming all events are synthetic and no real personal data or credentials are used anywhere. 

**Dependencies.** Phases 1–10 being substantially complete — this phase documents reality, not intentions. 

**Risks.** Writing documentation that describes what the team _meant_ to build rather than what actually works, which misleads anyone trying to run the project later. 

**Acceptance criteria.** - A teammate who did not write a given section can follow the README and run the full system from a clean checkout. - Every claim in the README traces back to something actually built and tested, not something planned. 

**Manual test commands.** Have one team member follow the README from scratch on a clean machine/environment and note anywhere it breaks or is unclear. 

**Expected output.** A working setup completed purely by following the README, with no undocumented manual steps. 

**Rollback / fallback plan.** If full documentation isn’t finished in time, prioritize setup/run instructions and the limitations section first — those matter most to an evaluator trying to understand what’s real. 

#### **Phase 12 — Deployment & Presentation Rehearsal Whole team — Days 12–14** 

**Objective.** Run the complete demo sequence reliably, more than once, before the actual presentation. 

**Files.** Operational only — no new code expected, aside from small stability fixes found during rehearsal. 

**Implementation tasks.** - Confirm the startup order: Kafka and HDFS first, then consumer, then API/dashboard, then producer. - Rehearse the full sequence: start producer in normal mode →show events arriving →show valid events in HDFS →switch producer to brute-force mode →show repeated failed logins →show an alert generated →show the alert on the dashboard →show the alert (or underlying events) in HDFS →explain what happens if the producer stops. - Time the full sequence and trim any slow or fragile steps. - Prepare a short recorded screen-capture backup of a successful full run, in case live infrastructure has issues on presentation day. - Assign clear presentation roles so all 5 team members have a speaking part tied to the track they built. - Do a final pass confirming no secrets, hardcoded credentials, or real personal data exist anywhere in the repo before it’s shared or presented. 

**Dependencies.** Everything — this phase only succeeds if Phases 1–11 are genuinely done, not just mostly done. 

**Risks.** The first fully live end-to-end run happening during the actual presentation instead of during rehearsal. 

**Acceptance criteria.** - The full demo sequence runs twice in a row without manual intervention or fixes in between runs. - Every team member can narrate the phase(s) they built without notes. - A backup recording exists in case live infrastructure fails on presentation day. 

**Manual test commands.** The full demo script itself, run start to finish, twice. 

**Expected output.** A clean, repeatable, narratable run of the entire pipeline. 

**Rollback / fallback plan.** If live infrastructure is unstable on presentation day, fall back to the recorded run and narrate over it honestly — evaluators generally respond far better to “here’s a recording because live infra is flaky, and here’s why” than to a failed live demo with no explanation. 

### **4. Definition of Done** 

The project is presentation-ready when the team can perform this sequence reliably, twice in a row: 

1. Start Kafka and HDFS. 

2. Start the consumer. 

11 

3. Start the dashboard/API. 

4. Start the producer in normal mode. 

5. Show events arriving. 

6. Show valid events stored in HDFS. 

7. Switch to brute-force mode. 

8. Show repeated failed logins. 

9. Show an alert being generated. 

10. Show the alert on the dashboard. 

11. Show the underlying event or alert data in HDFS. 

12. Explain what happens if the producer stops. 

#### **Minimum impressive version, if time runs short:** 

Producer -> Kafka -> Consumer -> HDFS | Rule-based alert | Dashboard 

Even this reduced version demonstrates the full data-engineering lifecycle — ingestion, validation, storage, detection, and serving — without pretending to be a complete enterprise platform. 

### **5. Suggested Final Repository Structure** 

Build this incrementally, phase by phase — don’t scaffold it all up front. 

cybersecurity-data-pipeline/ README.md architecture.md docker-compose.yml .env.example .gitignore requirements.txt producer/ producer.py event_generator.py schemas.py consumer/ consumer.py validator.py hdfs_writer.py quarantine.py detectors/ rules.py api/ server.py dashboard/ (Next.js application) tests/ test_validator.py test_detectors.py test_producer.py 

12 

docs/ event-schema.json demo-runbook.md 

### **6. What Not to Claim** 

Avoid presenting this project as something it isn’t. Do not claim it: 

- Detects every type of cyber threat. 

- Already uses artificial intelligence or machine learning. 

- Is production-ready. 

- Guarantees exactly-once processing without having actually tested the full source-to-sink chain under failure. 

- Is a complete SIEM platform. 

- Can handle millions of events merely because Kafka and HDFS are part of the stack. 

#### **Recommended framing for the presentation:** 

“This is an educational prototype of a real-time cyber-event data platform. It demonstrates streaming ingestion, validation, historical storage, simple rule-based detection, and dashboard serving. It establishes a foundation for future Spark-based analytics and machinelearning detection.” 

All events used throughout development, testing, and the live demo are synthetic. No real credentials, real personal data, real attack tooling, or unsafe security-testing behavior are used at any point in this project. 

_End of plan._ 

13 

