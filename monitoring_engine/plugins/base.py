from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class StepRule:
    name: str
    path: Path
    extensions: tuple[str, ...]
    max_stay_minutes: int | None = None


@dataclass(frozen=True)
class DeadlineRule:
    step: str
    required_tokens: tuple[str, ...]
    times_ist: tuple[time, ...]


class LOBPlugin(Protocol):
    name: str

    def steps(self) -> dict[str, StepRule]: ...

    def deadline_rules(self) -> tuple[DeadlineRule, ...]: ...

    def conversion_threshold_minutes(self, file_size_mb: float) -> int: ...

    def completion_step(self) -> str: ...
