# Enterprise Automation Monitoring Platform

Integrated Python platform for:
- Monitoring Engine
- FastAPI + WebSocket Dashboard
- Plugin Architecture
- AI Agent (rule-based anomaly detection)
- Email Alerting

## Enterprise Project Structure

```text
monitoring_engine/
  ai_agent.py            # rule-based anomaly detector
  alerts.py              # console + SMTP alerts
  config.py              # env-aware config management
  engine.py              # orchestrates monitor, SLA, AI, alerts
  event_bus.py           # central async event queue
  events.py              # typed event contracts
  exceptions.py          # domain exceptions
  logging_utils.py       # logging setup
  monitor.py             # continuous folder monitoring
  workflow.py            # workflow/SLA/dependency rules
  state_store.py         # sqlite persistence and analytics
  plugins/
    base.py              # plugin contract
    altruistia.py        # example plugin
    loader.py            # plugin loading system
    registry.py          # built-in plugin registry

monitoring_dashboard/
  app.py                 # FastAPI app and websockets
  services.py            # snapshot/query logic for UI
  templates/             # Tailwind + HTMX pages

docs/
  AI_AGENT_ARCHITECTURE.md

tests/
  test_workflow.py
  test_dashboard.py
  test_ai_agent.py
```

## Core Capabilities
- Config management via `EngineConfig.from_env()`.
- Structured logging via `logging_utils.configure_logging`.
- Error handling with domain exceptions (`MonitoringError`, `PluginLoadError`, `AlertDeliveryError`).
- Plugin loading system supporting registry + dynamic import fallback.
- Async event queue powering monitor/SLA/AI/alert workflows.
- Database integration via SQLite `StateStore` for persistence + restart recovery.
- AI agent analyzes event logs and emits `AI_INSIGHT` events.
- Dashboard streams real-time updates over WebSockets.

## Setup Instructions

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Optional email environment variables:

```bash
export MONITOR_EMAIL_ENABLED=true
export MONITOR_SMTP_HOST=smtp.yourcompany.local
export MONITOR_SMTP_PORT=25
export MONITOR_SMTP_SENDER=monitoring@yourcompany.com
export MONITOR_EMAIL_RECIPIENTS=ops@yourcompany.com,appowner@yourcompany.com
```

## Run Instructions

### 1) Run Monitoring Engine only

```bash
monitoring-platform --mode engine --lob altruistia --root ./data/Altruistia --state-db ./monitoring_state.db
```

### 2) Run Dashboard only

```bash
monitoring-platform --mode dashboard --state-db ./monitoring_state.db --root ./data/Altruistia --host 0.0.0.0 --port 8080
```

### 3) Run Engine + Dashboard together

```bash
monitoring-platform --mode all --lob altruistia --root ./data/Altruistia --state-db ./monitoring_state.db
```

## Example Plugin: Altruistia

`monitoring_engine/plugins/altruistia.py` includes:
- `STEP_1..STEP_4` paths
- required `C` and `PEND` files in STEP_1
- deadline checks at 07:30 and 08:30 IST
- stuck file checks
- intelligent conversion delay threshold + hard 120-min SLA
- completion step at STEP_4

## Test Framework

```bash
pytest -q
```

Includes tests for:
- Workflow SLA and completion rules
- Dashboard APIs
- AI anomaly detection rules
