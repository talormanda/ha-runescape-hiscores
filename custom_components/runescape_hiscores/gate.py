"""A tiny shared queue that spaces requests out."""

from __future__ import annotations

import asyncio
import time


class RequestGate:
    """Async context manager: one holder at a time, with a minimum gap between holders.

    The gap is measured from the moment the previous holder finished to the moment
    the next one starts. Waiters are served in order (asyncio.Lock is FIFO).
    """

    def __init__(self, gap_seconds: float) -> None:
        self._gap = gap_seconds
        self._lock = asyncio.Lock()
        self._last_end: float | None = None

    async def __aenter__(self) -> RequestGate:
        await self._lock.acquire()
        try:
            if self._last_end is not None:
                wait = self._gap - (time.monotonic() - self._last_end)
                if wait > 0:
                    await asyncio.sleep(wait)
        except BaseException:
            # Cancelled while waiting (e.g. the integration was unloaded): free the queue.
            self._lock.release()
            raise
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        self._last_end = time.monotonic()
        self._lock.release()
