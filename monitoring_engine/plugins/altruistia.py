from __future__ import annotations

from datetime import time
from pathlib import Path

from .base import DeadlineRule, StepRule


class AltruistiaPlugin:
    name = "altruistia"

    def __init__(self, root: Path) -> None:
        self.root = root

    def steps(self) -> dict[str, StepRule]:
        return {
            "STEP_1": StepRule("STEP_1", self.root / "STEP_1", (".txt",), max_stay_minutes=5),
            "STEP_2": StepRule("STEP_2", self.root / "STEP_2", (".txt",), max_stay_minutes=5),
            "STEP_3": StepRule("STEP_3", self.root / "STEP_3", (".edi",), max_stay_minutes=None),
            "STEP_4": StepRule("STEP_4", self.root / "STEP_4", tuple(), max_stay_minutes=None),
        }

    def deadline_rules(self) -> tuple[DeadlineRule, ...]:
        return (
            DeadlineRule("STEP_1", ("C", "PEND"), (time(7, 30), time(8, 30))),
        )

    def conversion_threshold_minutes(self, file_size_mb: float) -> int:
        # Adaptive heuristic for conversion runtime. Hard-breach still at 120 min.
        intelligent = max(30, min(120, int(file_size_mb / 7) + 20))
        return max(60, intelligent)

    def completion_step(self) -> str:
        return "STEP_4"
