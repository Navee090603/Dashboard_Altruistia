from __future__ import annotations

import asyncio

from .events import Event


class InMemoryEventBus:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[Event] = asyncio.Queue()

    async def publish(self, event: Event) -> None:
        await self._queue.put(event)

    async def consume(self) -> Event:
        return await self._queue.get()
