import asyncio
from typing import Awaitable, Callable

from curio.config import BUFFER_AHEAD, RUNG_WAIT_SECONDS
from curio.errors import CurioError
from curio.models import Rung

Generator = Callable[[int], Awaitable[Rung]]


class RungTimeout(CurioError):
    """A rung took longer than the wait cap. The caller ends the run."""


class RungBuffer:
    """Keeps rungs generated ahead of the player.

    Two invariants:
      1. Stay BUFFER_AHEAD rungs ahead — kick prefetch when the player
         *reaches* a tier, not when they finish it. Answering buys 10-15s.
      2. Never block on the buffer — wait on in-flight work, capped. Past the
         cap the caller ends the run rather than showing a spinner mid-game.
    """

    def __init__(
        self,
        generate: Generator,
        tier_count: int,
        ahead: int = BUFFER_AHEAD,
        wait_seconds: float = RUNG_WAIT_SECONDS,
    ):
        self._generate = generate
        self._tier_count = tier_count
        self._ahead = ahead
        self._wait_seconds = wait_seconds
        self._tasks: dict[int, asyncio.Task[Rung]] = {}

    def _start(self, tier_index: int) -> None:
        if tier_index in self._tasks or not 1 <= tier_index <= self._tier_count:
            return
        self._tasks[tier_index] = asyncio.create_task(self._generate(tier_index))

    async def reach(self, tier_index: int) -> None:
        """Player has arrived at tier_index. Ensure it and the next few exist."""
        for offset in range(0, self._ahead + 1):
            self._start(tier_index + offset)

    async def get(self, tier_index: int) -> Rung | None:
        """Return the rung, or None if generation failed (caller skips the tier).

        Raises RungTimeout if it took too long (caller ends the run). These
        are different outcomes and must stay distinguishable — see the class
        docstring in the plan.
        """
        self._start(tier_index)
        task = self._tasks.get(tier_index)
        if task is None:
            return None  # out of range — nothing to skip to
        try:
            # shield so a timeout here doesn't cancel the in-flight generation;
            # a later get() for the same tier can still use it.
            return await asyncio.wait_for(asyncio.shield(task), self._wait_seconds)
        except asyncio.TimeoutError:
            raise RungTimeout(f"tier {tier_index} exceeded {self._wait_seconds}s")
        except Exception:
            # Generation error. Tier is skipped; losing 1 of 15 is invisible.
            return None

    async def drain(self) -> None:
        """Await all in-flight prefetches. Tests and shutdown only."""
        if self._tasks:
            await asyncio.gather(*self._tasks.values(), return_exceptions=True)
