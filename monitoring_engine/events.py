from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class EventType(str, Enum):
    FILE_DISCOVERED = "FILE_DISCOVERED"
    FILE_MOVED = "FILE_MOVED"
    FILE_MISSING = "FILE_MISSING"
    FILE_LATE = "FILE_LATE"
    FILE_STUCK = "FILE_STUCK"
    CONVERSION_DELAY = "CONVERSION_DELAY"
    SLA_BREACH = "SLA_BREACH"
    WORKFLOW_COMPLETE = "WORKFLOW_COMPLETE"
    SYSTEM_RECOVERY = "SYSTEM_RECOVERY"
    AI_INSIGHT = "AI_INSIGHT"


class Severity(str, Enum):
    INFO = "INFO"
    WARN = "WARN"
    CRITICAL = "CRITICAL"


@dataclass(slots=True)
class Event:
    lob: str
    event_type: EventType
    severity: Severity
    message: str
    step: str | None = None
    file_name: str | None = None
    correlation_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
