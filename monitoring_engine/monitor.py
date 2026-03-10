from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .events import Event, EventType, Severity
from .plugins.base import LOBPlugin
from .state_store import StateStore


@dataclass
class PollingMonitor:
    plugin: LOBPlugin
    store: StateStore
    queue: asyncio.Queue[Event]
    interval_seconds: int = 2
    snapshots: dict[str, dict[str, int]] = field(default_factory=dict)

    async def run(self) -> None:
        steps = self.plugin.steps()
        for step_name in steps:
            self.snapshots.setdefault(step_name, {})

        while True:
            now = datetime.utcnow()
            for step_name, rule in steps.items():
                rule.path.mkdir(parents=True, exist_ok=True)
                current: dict[str, int] = {}
                for p in rule.path.iterdir():
                    if not p.is_file():
                        continue
                    if rule.extensions and p.suffix.lower() not in rule.extensions:
                        continue
                    size = p.stat().st_size
                    current[p.name] = size
                    if p.name not in self.snapshots[step_name]:
                        await self.queue.put(
                            Event(
                                lob=self.plugin.name,
                                step=step_name,
                                file_name=p.name,
                                event_type=EventType.FILE_DISCOVERED,
                                severity=Severity.INFO,
                                message=f"File discovered in {step_name}",
                                correlation_id=f"{self.plugin.name}:{step_name}:{p.name}",
                                metadata={"size_bytes": size},
                            )
                        )
                    self.store.upsert_file(self.plugin.name, step_name, p.name, now, size)

                removed = set(self.snapshots[step_name]) - set(current)
                for file_name in removed:
                    self.store.remove_file(self.plugin.name, step_name, file_name)
                    await self.queue.put(
                        Event(
                            lob=self.plugin.name,
                            step=step_name,
                            file_name=file_name,
                            event_type=EventType.FILE_MOVED,
                            severity=Severity.INFO,
                            message=f"File moved out of {step_name}",
                            correlation_id=f"{self.plugin.name}:{step_name}:{file_name}:moved",
                        )
                    )

                self.snapshots[step_name] = current

            await asyncio.sleep(self.interval_seconds)
