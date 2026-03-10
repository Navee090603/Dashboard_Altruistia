from __future__ import annotations

from datetime import datetime
from pathlib import Path

from monitoring_engine.plugins.altruistia import AltruistiaPlugin
from monitoring_engine.state_store import StateStore
from monitoring_engine.workflow import WorkflowTracker


def test_step2_delay_and_breach(tmp_path: Path) -> None:
    db = tmp_path / "state.db"
    store = StateStore(db)
    plugin = AltruistiaPlugin(tmp_path)
    tracker = WorkflowTracker(plugin=plugin, store=store)

    # very old STEP_2 file should trigger both delay + hard SLA breach
    old = datetime(2024, 1, 1, 0, 0, 0)
    store.upsert_file(plugin.name, "STEP_2", "C_BIG.txt", old, 700 * 1024 * 1024)

    events = tracker.evaluate_sla(datetime(2024, 1, 1, 3, 0, 0))
    types = {e.event_type.value for e in events}
    assert "CONVERSION_DELAY" in types
    assert "SLA_BREACH" in types


def test_completion_event_when_step4_has_file(tmp_path: Path) -> None:
    db = tmp_path / "state.db"
    store = StateStore(db)
    plugin = AltruistiaPlugin(tmp_path)
    tracker = WorkflowTracker(plugin=plugin, store=store)

    now = datetime(2024, 1, 1, 0, 0, 0)
    store.upsert_file(plugin.name, "STEP_4", "done.edi", now, 10)

    events = tracker.evaluate_sla(now)
    assert any(e.event_type.value == "WORKFLOW_COMPLETE" for e in events)
