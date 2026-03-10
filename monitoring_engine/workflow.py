from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .events import Event, EventType, Severity
from .plugins.base import LOBPlugin
from .state_store import StateStore


@dataclass
class WorkflowTracker:
    plugin: LOBPlugin
    store: StateStore
    timezone: str = "Asia/Kolkata"

    def evaluate_sla(self, now_utc: datetime) -> list[Event]:
        events: list[Event] = []
        now_ist = now_utc.astimezone(ZoneInfo(self.timezone))

        # Missing/late checks
        for deadline_rule in self.plugin.deadline_rules():
            step_files = self.store.files_in_step(self.plugin.name, deadline_rule.step)
            names = {name.upper() for name, *_ in step_files}
            for token in deadline_rule.required_tokens:
                missing = not any(token in n for n in names)
                if missing:
                    for t in deadline_rule.times_ist:
                        if now_ist.time() >= t:
                            events.append(
                                Event(
                                    lob=self.plugin.name,
                                    step=deadline_rule.step,
                                    event_type=EventType.FILE_LATE,
                                    severity=Severity.CRITICAL,
                                    message=f"{token} file not received by {t.strftime('%H:%M')} IST",
                                    correlation_id=f"{self.plugin.name}:{now_ist.date()}:{token}:{t}",
                                )
                            )

        # Stuck + conversion checks
        for step_name, step_rule in self.plugin.steps().items():
            files = self.store.files_in_step(self.plugin.name, step_name)
            for file_name, first_seen, _, size_bytes in files:
                age = now_utc - first_seen
                if step_rule.max_stay_minutes and age > timedelta(minutes=step_rule.max_stay_minutes):
                    events.append(
                        Event(
                            lob=self.plugin.name,
                            step=step_name,
                            file_name=file_name,
                            event_type=EventType.FILE_STUCK,
                            severity=Severity.CRITICAL,
                            message=(
                                f"{file_name} stuck in {step_name} for {int(age.total_seconds() // 60)} minutes"
                            ),
                            correlation_id=f"{self.plugin.name}:{step_name}:{file_name}:stuck",
                        )
                    )

                if step_name == "STEP_2":
                    age_minutes = int(age.total_seconds() // 60)
                    size_mb = size_bytes / (1024 * 1024)
                    threshold = self.plugin.conversion_threshold_minutes(size_mb)
                    if age_minutes > threshold:
                        events.append(
                            Event(
                                lob=self.plugin.name,
                                step=step_name,
                                file_name=file_name,
                                event_type=EventType.CONVERSION_DELAY,
                                severity=Severity.WARN,
                                message=f"Conversion delay: {age_minutes} min > intelligent threshold {threshold} min",
                                correlation_id=f"{self.plugin.name}:step2:{file_name}:delay",
                                metadata={"threshold": threshold},
                            )
                        )
                    if age_minutes > 120:
                        events.append(
                            Event(
                                lob=self.plugin.name,
                                step=step_name,
                                file_name=file_name,
                                event_type=EventType.SLA_BREACH,
                                severity=Severity.CRITICAL,
                                message="STEP_2 conversion exceeded hard SLA of 120 minutes",
                                correlation_id=f"{self.plugin.name}:step2:{file_name}:120",
                            )
                        )

        # Dependencies
        step1_files = self.store.files_in_step(self.plugin.name, "STEP_1")
        step2_files = self.store.files_in_step(self.plugin.name, "STEP_2")
        step3_files = self.store.files_in_step(self.plugin.name, "STEP_3")
        if not step1_files and step2_files:
            events.append(
                Event(
                    lob=self.plugin.name,
                    step="STEP_2",
                    event_type=EventType.SLA_BREACH,
                    severity=Severity.WARN,
                    message="Dependency anomaly: STEP_1 empty while STEP_2 has files",
                )
            )
        if step2_files and not step3_files:
            oldest_step2 = min(step2_files, key=lambda x: x[1])
            if now_utc - oldest_step2[1] > timedelta(minutes=10):
                events.append(
                    Event(
                        lob=self.plugin.name,
                        step="STEP_3",
                        event_type=EventType.FILE_MISSING,
                        severity=Severity.CRITICAL,
                        message="STEP_3 EDI files not appearing while STEP_2 has backlog",
                    )
                )

        # Completion
        completion_files = self.store.files_in_step(self.plugin.name, self.plugin.completion_step())
        if completion_files:
            events.append(
                Event(
                    lob=self.plugin.name,
                    step=self.plugin.completion_step(),
                    event_type=EventType.WORKFLOW_COMPLETE,
                    severity=Severity.INFO,
                    message="Workflow complete. Sending completion mail.",
                )
            )

        return events
