from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from .ai_agent import RuleBasedAIAgent
from .alerts import AlertService
from .config import EngineConfig
from .event_bus import InMemoryEventBus
from .events import Event, EventType, Severity
from .exceptions import AlertDeliveryError
from .monitor import PollingMonitor
from .plugins.base import LOBPlugin
from .state_store import StateStore
from .workflow import WorkflowTracker

logger = logging.getLogger(__name__)


class MonitoringEngine:
    def __init__(self, plugin: LOBPlugin, config: EngineConfig | None = None) -> None:
        self.config = config or EngineConfig.from_env()
        self.plugin = plugin
        self.store = StateStore(self.config.state_db_path)
        self.event_bus = InMemoryEventBus()
        self.alerts = AlertService(console=self.config.enable_console_alerts, email_config=self.config.email)
        self.monitor = PollingMonitor(
            plugin=self.plugin,
            store=self.store,
            queue=self.event_bus._queue,
            interval_seconds=self.config.poll_interval_seconds,
        )
        self.workflow = WorkflowTracker(plugin=self.plugin, store=self.store, timezone=self.config.timezone)
        self.ai_agent = RuleBasedAIAgent(store=self.store, lob=self.plugin.name)
        self.sent_correlation_ids: set[str] = set()

    async def run(self) -> None:
        logger.info("Starting monitoring engine for LOB=%s", self.plugin.name)
        await self.event_bus.publish(
            Event(
                lob=self.plugin.name,
                event_type=EventType.SYSTEM_RECOVERY,
                severity=Severity.INFO,
                message="System started/recovered, resuming monitoring.",
            )
        )
        await asyncio.gather(self.monitor.run(), self._event_consumer(), self._sla_loop(), self._ai_loop())

    async def _event_consumer(self) -> None:
        while True:
            event = await self.event_bus.consume()
            self.store.log_event(event)
            if event.severity in {Severity.WARN, Severity.CRITICAL} or event.event_type in {
                EventType.WORKFLOW_COMPLETE,
                EventType.AI_INSIGHT,
            }:
                if event.correlation_id and event.correlation_id in self.sent_correlation_ids:
                    continue
                if event.correlation_id:
                    self.sent_correlation_ids.add(event.correlation_id)
                try:
                    await self.alerts.send(event)
                except AlertDeliveryError as exc:
                    logger.exception("Alert delivery failed: %s", exc)

    async def _sla_loop(self) -> None:
        while True:
            now = datetime.utcnow()
            for event in self.workflow.evaluate_sla(now):
                await self.event_bus.publish(event)
            await asyncio.sleep(self.config.sla_check_interval_seconds)

    async def _ai_loop(self) -> None:
        while True:
            now = datetime.utcnow()
            for insight in self.ai_agent.analyze(now):
                await self.event_bus.publish(insight)
            await asyncio.sleep(self.config.ai_check_interval_seconds)
