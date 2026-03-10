# Altruistia Automation Monitoring Platform – Enterprise Architecture

## 1) Full Architecture Diagram

```mermaid
flowchart LR
    subgraph Sources[File Sources / Upstream Jobs]
      A1[C File]
      A2[PEND File]
      TJ[Tidal Scheduler]
      ED[Edifecs TXT→EDI Conversion]
    end

    subgraph FS[Windows File System]
      S1[STEP_1\\nC:\\Users\\karun\\Downloads\\Altruistia\\STEP_1]
      S2[STEP_2\\nC:\\Users\\karun\\Downloads\\Altruistia\\STEP_2]
      S3[STEP_3\\nC:\\Users\\karun\\Downloads\\Altruistia\\STEP_3]
      S4[STEP_4\\nC:\\Users\\karun\\Downloads\\Altruistia\\STEP_4]
    end

    subgraph Core[Python Monitoring Core]
      FW[File Watcher Service\\n(Watchdog + Polling Fallback)]
      ORCH[Workflow Orchestrator\\n(State Machine)]
      SLA[SLA Engine\\n(Time windows + TTL checks)]
      DEP[Dependency Analyzer\\n(Causal/negative scenario rules)]
      EVT[Event Bus\\n(RabbitMQ/Redis Streams)]
      ALRT[Alert & Notification Service\\n(SMTP/Exchange)]
      AI[AI Anomaly Agent\\n(ML + Rule hybrid)]
      PLUG[LOB Plugin Runtime\\n(Entry-point based)]
    end

    subgraph Data[Persistence]
      PG[(PostgreSQL\\nOperational + Audit)]
      TS[(TimescaleDB/PG partitions\\nMetrics & SLA trends)]
      RED[(Redis\\nCache + dedupe + throttling)]
      OBJ[(MinIO/NAS\\nEvent payload archive)]
    end

    subgraph UI[Ops Experience]
      API[FastAPI Backend\\nREST + WebSocket]
      DASH[Dashboard\\nReact/Vite or HTMX UI]
      QDRV[Q: Network Drive Publish\\nStatic Dashboard Build + Reports]
    end

    A1 --> S1
    A2 --> S1
    TJ --> S2
    ED --> S3

    S1 --> FW
    S2 --> FW
    S3 --> FW
    S4 --> FW

    FW --> EVT
    EVT --> ORCH
    ORCH --> SLA
    ORCH --> DEP
    ORCH --> ALRT
    ORCH --> AI
    PLUG --> ORCH

    ORCH --> PG
    SLA --> TS
    AI --> TS
    ORCH --> RED
    EVT --> OBJ

    PG --> API
    TS --> API
    RED --> API
    API --> DASH
    DASH --> QDRV
    ALRT --> MAIL[Email Recipients / DL]
```

### Runtime flow summary
1. File events are captured from STEP_1..STEP_4 using OS watcher + safety polling.
2. Events are normalized and published to event bus.
3. Workflow state machine correlates events by run key (LOB + business date + file type).
4. SLA engine evaluates time windows (7:30/8:30 arrivals, 5-minute dwell, 120-minute conversion).
5. Dependency analyzer emits root-cause/blocked-stage alerts.
6. Notifications sent to email DL; dashboard receives real-time updates through WebSocket.
7. Monitoring ends after STEP_4 completion mail is sent.

---

## 2) Technology Stack

### Core platform
- **Python 3.12** (type hints, asyncio, strong ecosystem).
- **FastAPI** for API + WebSocket + health endpoints.
- **Watchdog** for filesystem events on Windows.
- **APScheduler / Celery Beat** for SLA schedule checks (7:30 AM, 8:30 AM IST).
- **Pydantic v2** for event/schema validation.

### Messaging & processing
- **RabbitMQ** (preferred for robust routing, retry DLQ), or **Redis Streams** for lighter local setup.
- **Celery/RQ workers** for async alerting, SLA evaluation, AI scoring.

### Data layer
- **PostgreSQL** as system-of-record.
- **TimescaleDB extension** (optional) for time-series SLA metrics.
- **Redis** for idempotency keys, alert suppression windows, quick dashboard counters.

### UI/visualization
- **React + Vite** (or lightweight server-rendered HTMX).
- **Plotly/Apache ECharts** for SLA and throughput charts.

### Notifications
- **SMTP (Exchange/O365 relay)** for enterprise emails.
- Template engine: **Jinja2** for alert bodies.

### AI layer
- **scikit-learn / PyOD** for anomaly detection baseline.
- Optional future: **LLM service wrapper** for explanation narratives.

### Operations
- **Windows service** (NSSM/WinSW) or Docker Desktop if allowed.
- **Prometheus metrics endpoint** + **Grafana** (optional).

---

## 3) Suggested Folder Structure

```text
altruistia-monitoring/
├─ apps/
│  ├─ api/                         # FastAPI app
│  ├─ worker/                      # async workers (alerts, SLA, AI)
│  └─ scheduler/                   # APScheduler/Celery Beat jobs
├─ core/
│  ├─ domain/                      # entities: FileEvent, WorkflowRun, Alert
│  ├─ orchestrator/                # workflow state machine
│  ├─ sla_engine/                  # SLA rules and calculators
│  ├─ dependency_engine/           # blocked-stage reasoning
│  ├─ notification/                # email adapters + templates
│  ├─ event_bus/                   # producer/consumer abstractions
│  └─ monitoring/                  # watcher/poller adapters
├─ plugins/
│  ├─ altruistia/                  # default LOB plugin
│  │  ├─ plugin.py
│  │  ├─ rules.yaml                # step paths, SLA windows, file patterns
│  │  └─ scenarios.yaml            # negative scenario mappings
│  └─ <future_lob>/
├─ ai/
│  ├─ features/                    # feature extraction from event stream
│  ├─ models/                      # model definitions and serialized models
│  ├─ inference/
│  └─ feedback/                    # analyst feedback loop
├─ dashboard/
│  ├─ ui/
│  └─ static_build/                # publishable artifacts for Q drive
├─ infra/
│  ├─ docker/
│  ├─ scripts/                     # service install/start scripts
│  ├─ sql/
│  └─ config/
├─ tests/
│  ├─ unit/
│  ├─ integration/
│  └─ contract/
└─ docs/
   ├─ architecture/
   ├─ runbooks/
   └─ onboarding/
```

---

## 4) Component Responsibilities

- **File Monitoring Service**
  - Watches STEP_1..STEP_4 directories.
  - Emits `FileDiscovered`, `FileMoved`, `FileAged`, `FileMissing` events.
  - Maintains file hash/size stabilization check to avoid partial file pickup.

- **Workflow Orchestrator**
  - Tracks per-run lifecycle: `WAIT_STEP_1 -> IN_STEP_1 -> IN_STEP_2 -> IN_STEP_3 -> COMPLETED`.
  - Correlates C and PEND arrival requirements in STEP_1.
  - Closes run when STEP_4 reached and completion notification sent.

- **SLA Monitoring Engine**
  - Hard time checks: 7:30 AM IST, 8:30 AM IST file-received deadlines.
  - Dwell check: STEP_1 max 5 minutes.
  - Conversion check: STEP_2 max 120 minutes for TXT→EDI.
  - Handles timezone explicitly as `Asia/Kolkata`.

- **Dependency Failure Engine**
  - Emits causal alerts:
    - STEP_1 missing => STEP_2 impossible
    - STEP_2 stuck => STEP_3 impossible
  - Adds impacted downstream stage + probable owner/system.

- **Email Alert System**
  - Severity levels: `INFO`, `WARN`, `CRITICAL`.
  - Supports deduplication, suppression windows, escalation matrix.
  - Sends completion mail when STEP_4 observed.

- **Event Tracking/Audit**
  - Immutable event log for every state transition and alert.
  - Trace IDs for root-cause debugging.

- **Real-time Dashboard**
  - Live status board by stage.
  - SLA timer widgets (countdown / breach markers).
  - Incident timeline and acknowledgement panel.

- **Plugin Runtime**
  - Loads LOB-specific rules from plugin packages (paths, patterns, SLA thresholds).
  - Core engine remains unchanged when adding new LOB.

- **AI Agent**
  - Detects abnormal conversion latency, unusual file size patterns, missing sequence behavior.
  - Produces risk score and explanation text.

---

## 5) Database Recommendation

### Primary: PostgreSQL
Use PostgreSQL as the default authoritative store.

**Why:**
- Strong transactional guarantees for workflow state and alerts.
- JSONB for flexible plugin-specific metadata.
- Mature indexing + partitioning for event history.

### Suggested schema domains
- `lob`
- `workflow_run`
- `file_event`
- `sla_evaluation`
- `alert`
- `alert_delivery`
- `dependency_incident`
- `plugin_config`
- `ai_score`
- `audit_log`

### Time-series option
- Add TimescaleDB hypertables for `file_event`, `sla_evaluation`, `ai_score` to simplify trend queries.

---

## 6) Event Processing Model

### Event types
- `FILE_ARRIVED`
- `FILE_STABLE`
- `FILE_MOVED`
- `STEP_TIMEOUT`
- `SLA_BREACH`
- `DEPENDENCY_BLOCKED`
- `PROCESS_COMPLETED`

### Processing pattern
- **Event-driven + scheduled hybrid**:
  - Event-driven for file lifecycle transitions.
  - Scheduled checks for strict clock-based SLAs (7:30/8:30 IST).

### Reliability controls
- At-least-once processing with idempotent consumers.
- Dead-letter queue for poison messages.
- Retry policy with exponential backoff.
- Alert dedupe key: `LOB + BusinessDate + Step + Rule`.

### Correlation key strategy
- `correlation_id = LOB:business_date:file_group`.
- File group for Altruistia STEP_1 = `{C, PEND}`.

---

## 7) Plugin Architecture Design

### Goal
Add a new LOB by dropping a plugin package/config, without changing core.

### Interface contract
```python
class LOBPlugin(Protocol):
    name: str
    version: str

    def get_paths(self) -> dict[str, str]: ...
    def get_file_rules(self) -> list[dict]: ...
    def get_sla_rules(self) -> list[dict]: ...
    def get_dependency_rules(self) -> list[dict]: ...
    def get_notification_policy(self) -> dict: ...
```

### Plugin loading
- Use Python entry points (`pyproject.toml`) or plugin registry folder scan.
- Validate plugin manifests via JSON schema/Pydantic.
- Support hot-reload with safe version pinning.

### Altruistia plugin example (config-driven)
- Paths:
  - STEP_1..STEP_4 Windows directories
- Required files in STEP_1: `C`, `PEND`
- SLA rules:
  - Missing by 07:30 IST => alert
  - Missing by 08:30 IST => alert
  - STEP_1 dwell > 5 min => alert
  - STEP_2 conversion > 120 min => alert
- Completion rule:
  - File reaches STEP_4 => send completion mail + close run

---

## 8) AI Agent Integration Design

### Phase 1 (rule-assisted anomaly detection)
- Feature inputs:
  - File size, arrival time, inter-step transition latency, day-of-week seasonality.
- Models:
  - Isolation Forest / Local Outlier Factor on latency and size distributions.
- Output:
  - `risk_score (0-1)`, `anomaly_type`, `explanation`.

### Phase 2 (adaptive SLA)
- Learn dynamic conversion baseline (instead of fixed 120 min only).
- Predict ETA for STEP_2→STEP_3 and early warning before breach.

### Human-in-the-loop
- Dashboard action: mark AI alert as true/false positive.
- Feedback stored and periodically used for retraining.

### Safety controls
- AI cannot suppress critical deterministic SLA alerts.
- AI provides additional signal, not single source of truth.

---

## 9) Deployment Strategy for Local Network (including Q drive)

### Topology
- **Single on-prem Windows server/VM** hosting:
  - File watcher workers
  - API + dashboard backend
  - PostgreSQL + Redis (+ RabbitMQ optional)
- Dashboard static build copied/published to **Q:\\** shared location.

### Access model
- Backend runs on local server IP (e.g., `http://10.x.x.x:8000`).
- Q drive hosts:
  - Static UI bundle
  - Daily reports/exports
  - Runbook shortcuts
- If browser security blocks API calls from file share, expose dashboard via internal IIS/Nginx reverse proxy and map Q drive to report artifacts only.

### Deployment steps
1. Install Python runtime and services.
2. Configure Altruistia plugin paths and SLA thresholds.
3. Create Windows service wrappers for API, worker, scheduler.
4. Initialize DB schema and seed plugin configuration.
5. Configure SMTP relay + distribution list.
6. Publish dashboard build to Q drive share.
7. Run smoke tests for each negative scenario and completion path.

### High availability (future)
- Active-passive monitoring nodes with shared DB.
- Leader election for scheduler.
- Centralized log aggregation (ELK/OpenSearch).

---

## Negative Scenario Matrix (Operational)

| Scenario | Detection Rule | Alert Severity | Action |
|---|---|---|---|
| C file missing by 7:30 IST | STEP_1 required pattern not found | CRITICAL | Notify ops + app owner |
| PEND file missing by 8:30 IST | STEP_1 required pattern not found | CRITICAL | Escalate to L2 |
| File in STEP_1 > 5 min | dwell timer exceeded | CRITICAL | Flag Tidal transfer issue |
| STEP_2 > 120 min | conversion timer exceeded | WARN/CRITICAL (configurable) | Notify Edifecs support |
| STEP_1 absent causes STEP_2 block | dependency rule | CRITICAL | Root-cause alert with blocked downstream |
| STEP_2 stuck causes STEP_3 block | dependency rule | CRITICAL | Root-cause alert with blocked downstream |
| STEP_4 reached | completion event | INFO | Send process completed mail |

---

## Recommended Implementation Sequence
1. Build event model + watcher + orchestrator skeleton.
2. Add Altruistia plugin and deterministic SLA rules.
3. Implement alerting and dashboard live feed.
4. Add dependency engine and scenario matrix.
5. Add AI scoring service with read-only advisory alerts.
6. Harden with tests, runbooks, and operational dashboards.
