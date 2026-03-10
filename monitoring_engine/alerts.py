from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from .config import EmailConfig
from .events import Event
from .exceptions import AlertDeliveryError


logger = logging.getLogger(__name__)


class AlertService:
    def __init__(self, *, console: bool = True, email_config: EmailConfig | None = None) -> None:
        self.console = console
        self.email_config = email_config or EmailConfig()

    async def send(self, event: Event) -> None:
        if self.console:
            logger.warning(
                "[%s] %s lob=%s step=%s file=%s msg=%s",
                event.severity.value,
                event.event_type.value,
                event.lob,
                event.step,
                event.file_name,
                event.message,
            )

        if self.email_config.enabled:
            try:
                self._send_email(event)
            except Exception as exc:  # noqa: BLE001
                raise AlertDeliveryError(str(exc)) from exc

    def _send_email(self, event: Event) -> None:
        msg = EmailMessage()
        msg["Subject"] = f"[{event.severity.value}] {event.event_type.value} - {event.lob}"
        msg["From"] = self.email_config.smtp_sender
        msg["To"] = ", ".join(self.email_config.smtp_recipients)
        msg.set_content(
            "\n".join(
                [
                    f"LOB: {event.lob}",
                    f"Step: {event.step}",
                    f"File: {event.file_name}",
                    f"Event: {event.event_type.value}",
                    f"Severity: {event.severity.value}",
                    f"Message: {event.message}",
                    f"Correlation ID: {event.correlation_id}",
                ]
            )
        )

        with smtplib.SMTP(self.email_config.smtp_host, self.email_config.smtp_port, timeout=10) as smtp:
            smtp.send_message(msg)
