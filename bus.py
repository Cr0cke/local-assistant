import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

Handler = Callable[..., Awaitable[None] | None]


class EventBus:
    def __init__(self):
        self._listeners: dict[str, list[Handler]] = defaultdict(list)

    def on(self, event: str, handler: Handler) -> None:
        self._listeners[event].append(handler)

    async def emit(self, event: str, *args: Any, **kwargs: Any) -> None:
        tasks = []
        for handler in self._listeners.get(event, []):
            res = handler(*args, **kwargs)
            if asyncio.iscoroutine(res):
                tasks.append(res)
        if tasks:
            await asyncio.gather(*tasks)
