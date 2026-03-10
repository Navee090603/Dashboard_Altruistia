from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .events import Event, EventType, Severity
from .state_store import StateStore


@dataclass
class RuleBasedAIAgent:
    """Rule-based anomaly detector with future LLM-ready insight hooks."""

    store: StateStore
    lob: str

    def analyze(self, now_utc: datetime) -> list[Event]:
        insights: list[Event] = []

        today_start = datetime(now_utc.year, now_utc.month, now_utc.day)
        yesterday_start = today_start - timedelta(days=1)

        # 1) Repeated SLA breaches
        today_breaches = self.store.count_events(self.lob, EventType.SLA_BREACH.value, today_start, now_utc)
        if today_breaches >= 3:
            insights.append(
                Event(
                    lob=self.lob,
                    event_type=EventType.AI_INSIGHT,
                    severity=Severity.WARN,
                    message=f"Repeated SLA breaches detected today ({today_breaches} events).",
                    correlation_id=f"ai:{self.lob}:{today_start.date()}:sla-breach",
                    metadata={"category": "repeated_sla_breach", "count": today_breaches},
                )
            )

        # 2) Conversion delay trend change
        today_delays = self.store.count_events(self.lob, EventType.CONVERSION_DELAY.value, today_start, now_utc)
        yday_delays = self.store.count_events(self.lob, EventType.CONVERSION_DELAY.value, yesterday_start, today_start)
        if yday_delays > 0 and today_delays > yday_delays:
            increase = int(((today_delays - yday_delays) / yday_delays) * 100)
            if increase >= 40:
                insights.append(
                    Event(
                        lob=self.lob,
                        event_type=EventType.AI_INSIGHT,
                        severity=Severity.WARN,
                        message=f"Conversion delays increased by {increase}% today.",
                        correlation_id=f"ai:{self.lob}:{today_start.date()}:conversion-increase",
                        metadata={
                            "category": "conversion_delay_trend",
                            "today": today_delays,
                            "yesterday": yday_delays,
                            "increase_pct": increase,
                        },
                    )
                )

        # 3) Missing outputs pattern (STEP_3 missing)
        missing_outputs = self.store.count_events(self.lob, EventType.FILE_MISSING.value, today_start, now_utc, step="STEP_3")
        if missing_outputs >= 2:
            insights.append(
                Event(
                    lob=self.lob,
                    event_type=EventType.AI_INSIGHT,
                    severity=Severity.CRITICAL,
                    message="Missing STEP_3 output pattern detected.",
                    correlation_id=f"ai:{self.lob}:{today_start.date()}:missing-step3",
                    metadata={"category": "missing_outputs", "count": missing_outputs},
                )
            )

        # 4) Files frequently stuck in STEP_1
        stuck_step1 = self.store.count_events(self.lob, EventType.FILE_STUCK.value, today_start, now_utc, step="STEP_1")
        if stuck_step1 >= 2:
            insights.append(
                Event(
                    lob=self.lob,
                    event_type=EventType.AI_INSIGHT,
                    severity=Severity.WARN,
                    message="Files frequently stuck in STEP_1.",
                    correlation_id=f"ai:{self.lob}:{today_start.date()}:step1-stuck",
                    metadata={"category": "step1_stuck_pattern", "count": stuck_step1},
                )
            )

        # 5) General workflow pattern anomaly (burst of criticals)
        critical_events = self.store.count_by_severity(self.lob, "CRITICAL", today_start, now_utc)
        if critical_events >= 5:
            insights.append(
                Event(
                    lob=self.lob,
                    event_type=EventType.AI_INSIGHT,
                    severity=Severity.CRITICAL,
                    message="Workflow pattern anomaly: unusually high critical event volume today.",
                    correlation_id=f"ai:{self.lob}:{today_start.date()}:critical-burst",
                    metadata={"category": "workflow_pattern_anomaly", "critical_count": critical_events},
                )
            )

        return insights
