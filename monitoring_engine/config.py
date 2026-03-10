from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EmailConfig:
    enabled: bool = False
    smtp_host: str = "localhost"
    smtp_port: int = 25
    smtp_sender: str = "monitoring@localhost"
    smtp_recipients: tuple[str, ...] = ("ops@localhost",)


@dataclass(frozen=True)
class EngineConfig:
    poll_interval_seconds: int = 2
    sla_check_interval_seconds: int = 30
    ai_check_interval_seconds: int = 60
    timezone: str = "Asia/Kolkata"
    state_db_path: Path = Path("monitoring_state.db")
    log_level: str = "INFO"
    enable_console_alerts: bool = True
    email: EmailConfig = EmailConfig()

    @staticmethod
    def from_env() -> "EngineConfig":
        recipients = tuple(
            r.strip() for r in os.getenv("MONITOR_EMAIL_RECIPIENTS", "ops@localhost").split(",") if r.strip()
        )
        email_cfg = EmailConfig(
            enabled=os.getenv("MONITOR_EMAIL_ENABLED", "false").lower() == "true",
            smtp_host=os.getenv("MONITOR_SMTP_HOST", "localhost"),
            smtp_port=int(os.getenv("MONITOR_SMTP_PORT", "25")),
            smtp_sender=os.getenv("MONITOR_SMTP_SENDER", "monitoring@localhost"),
            smtp_recipients=recipients or ("ops@localhost",),
        )
        return EngineConfig(
            poll_interval_seconds=int(os.getenv("MONITOR_POLL_SECONDS", "2")),
            sla_check_interval_seconds=int(os.getenv("MONITOR_SLA_SECONDS", "30")),
            ai_check_interval_seconds=int(os.getenv("MONITOR_AI_SECONDS", "60")),
            timezone=os.getenv("MONITOR_TZ", "Asia/Kolkata"),
            state_db_path=Path(os.getenv("MONITOR_DB_PATH", "monitoring_state.db")),
            log_level=os.getenv("MONITOR_LOG_LEVEL", "INFO"),
            enable_console_alerts=os.getenv("MONITOR_CONSOLE_ALERTS", "true").lower() == "true",
            email=email_cfg,
        )
