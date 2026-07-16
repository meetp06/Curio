import asyncio

import pytest

from curio.buffer import RungBuffer, RungTimeout
from curio.models import Rung


def _rung(tier_index):
    return Rung(
        tier_index=tier_index,
        stem=f"q{tier_index}",
        options=["a", "b", "c", "d"],
        correct_index=0,
        explanation="e",
    )


class FakeGenerator:
    def __init__(self, delay=0.0, fail_tiers=()):
        self.delay = delay
        self.fail_tiers = set(fail_tiers)
        self.requested: list[int] = []

    async def __call__(self, tier_index: int) -> Rung:
        self.requested.append(tier_index)
        if self.delay:
            await asyncio.sleep(self.delay)
        if tier_index in self.fail_tiers:
            raise RuntimeError(f"tier {tier_index} failed")
        return _rung(tier_index)


async def test_reach_prefetches_two_ahead():
    gen = FakeGenerator()
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    await asyncio.sleep(0)  # let background tasks start
    await buf.drain()
    assert 2 in gen.requested and 3 in gen.requested


async def test_get_returns_prefetched_rung_without_regenerating():
    gen = FakeGenerator()
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    await buf.drain()
    before = len(gen.requested)
    rung = await buf.get(2)
    assert rung.tier_index == 2
    assert len(gen.requested) == before  # served from buffer, not regenerated


async def test_get_waits_on_inflight_rather_than_starting_a_second_call():
    gen = FakeGenerator(delay=0.05)
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    rung = await buf.get(2)
    assert rung.tier_index == 2
    assert gen.requested.count(2) == 1  # exactly one call, not two


async def test_timeout_raises_rather_than_returning_none():
    # Timeout must be distinguishable from failure: the caller ends the run
    # here, but skips the tier on failure. Same return value would conflate them.
    gen = FakeGenerator(delay=5.0)
    buf = RungBuffer(generate=gen, tier_count=15, wait_seconds=0.01)
    await buf.reach(1)
    with pytest.raises(RungTimeout):
        await buf.get(2)


async def test_timeout_reuses_inflight_generation_instead_of_regenerating():
    # The shield in get() must keep a timed-out task alive so a later get()
    # for the same tier reuses it instead of starting generation over.
    gen = FakeGenerator(delay=0.05)
    buf = RungBuffer(generate=gen, tier_count=15, wait_seconds=0.01)
    await buf.reach(1)
    with pytest.raises(RungTimeout):
        await buf.get(2)
    await buf.drain()  # let the still-running in-flight generation finish
    rung = await buf.get(2)
    assert rung.tier_index == 2
    assert gen.requested.count(2) == 1  # reused, not regenerated


async def test_failed_tier_returns_none_so_caller_can_skip_it():
    gen = FakeGenerator(fail_tiers=[2])
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    await buf.drain()
    assert await buf.get(2) is None  # skippable, not fatal
    assert (await buf.get(3)).tier_index == 3  # ladder survives


async def test_prefetch_does_not_run_past_the_last_tier():
    gen = FakeGenerator()
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(14)
    await buf.drain()
    assert 16 not in gen.requested
