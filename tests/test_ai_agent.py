from __future__ import annotations

from datetime import datetime
from pathlib import Path

from monitoring_engine.ai_agent import RuleBasedAIAgent
from monitoring_engine.events import Event, EventType, Severity
from monitoring_engine.state_store import StateStore


def _log(store: StateStore, lob: str, event_type: EventType, created_at: datetime, step: str | None = None) -> None:
    store.log_event(
        Event(
            lob=lob,
            event_type=event_type,
            severity=Severity.CRITICAL if event_type == EventType.SLA_BREACH else Severity.WARN,
            message="seed",
            step=step,
            created_at=created_at,
        )
    )


def test_ai_agent_detects_conversion_trend_and_step1_stuck(tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.db")
    lob = "altruistia"

    # Yesterday: 5 conversion delays
    for hour in range(5):
        _log(store, lob, EventType.CONVERSION_DELAY, datetime(2024, 1, 1, hour, 0, 0))

    # Today: 8 conversion delays (+60%), plus STEP_1 stuck events
    for hour in range(8):
        _log(store, lob, EventType.CONVERSION_DELAY, datetime(2024, 1, 2, hour, 0, 0))
    _log(store, lob, EventType.FILE_STUCK, datetime(2024, 1, 2, 9, 0, 0), step="STEP_1")
    _log(store, lob, EventType.FILE_STUCK, datetime(2024, 1, 2, 10, 0, 0), step="STEP_1")

    agent = RuleBasedAIAgent(store=store, lob=lob)
    insights = agent.analyze(datetime(2024, 1, 2, 12, 0, 0))

    messages = [i.message for i in insights]
    assert any("Conversion delays increased" in m for m in messages)
    assert any("Files frequently stuck in STEP_1" in m for m in messages)


def test_ai_agent_detects_missing_output_pattern(tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.db")
    lob = "altruistia"

    _log(store, lob, EventType.FILE_MISSING, datetime(2024, 1, 2, 8, 0, 0), step="STEP_3")
    _log(store, lob, EventType.FILE_MISSING, datetime(2024, 1, 2, 9, 0, 0), step="STEP_3")

    agent = RuleBasedAIAgent(store=store, lob=lob)
    insights = agent.analyze(datetime(2024, 1, 2, 12, 0, 0))

    assert any(i.event_type == EventType.AI_INSIGHT for i in insights)
    assert any("Missing STEP_3 output pattern" in i.message for i in insights)
