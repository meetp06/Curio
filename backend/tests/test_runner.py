import pytest

from curio.errors import CurioError
from curio.models import LadderSpec, Rung, Tier
from curio.runner import RunBudgetExceeded, Runner


def _spec(topic="DCF modeling"):
    return LadderSpec(
        topic=topic, tiers=[Tier(index=i, focus=f"f{i}") for i in range(1, 16)]
    )


def _rung(tier_index):
    return Rung(
        tier_index=tier_index,
        stem=f"q{tier_index}",
        options=["a", "b", "c", "d"],
        correct_index=0,
        explanation="e",
    )


class FakeLibrary:
    def __init__(self, hit: LadderSpec | None = None):
        self.hit = hit
        self.stored: list[tuple[str, LadderSpec]] = []
        self.lookups = 0

    def lookup(self, topic):
        self.lookups += 1
        return self.hit

    def store(self, topic, spec):
        self.stored.append((topic, spec))


class FakeRunStore:
    def __init__(self, depths=()):
        self.depths = list(depths)
        self.saved: list[dict] = []

    def depths_for_topic(self, normalized):
        return self.depths

    def create_run(self, run_id, player_id, topic, normalized):
        self.saved.append({"run_id": run_id, "topic": topic})

    def record_answer(self, run_id, tier_index, chosen, correct):
        pass

    def finish_run(self, run_id, depth):
        pass


def _runner(library, plan_calls=None, materialize_calls=None):
    plan_calls = plan_calls if plan_calls is not None else []
    materialize_calls = materialize_calls if materialize_calls is not None else []

    def fake_plan(topic):
        plan_calls.append(topic)
        return _spec(topic)

    def fake_materialize(spec, tier_index):
        materialize_calls.append(tier_index)
        return _rung(tier_index)

    return Runner(
        plan=fake_plan,
        materialize=fake_materialize,
        library=library,
        store=FakeRunStore(),
    )


async def test_cold_topic_plans_and_stores_the_spec():
    library = FakeLibrary(hit=None)
    plan_calls = []
    runner = _runner(library, plan_calls=plan_calls)

    run_id, rung = await runner.start("DCF modeling", player_id="p1")

    assert plan_calls == ["DCF modeling"]
    assert len(library.stored) == 1
    assert rung.tier_index == 1
    assert run_id


async def test_warm_topic_reuses_spec_and_never_plans():
    library = FakeLibrary(hit=_spec())
    plan_calls = []
    runner = _runner(library, plan_calls=plan_calls)

    _, rung = await runner.start("DCF modeling", player_id="p1")

    assert plan_calls == []  # step 3 of the cold flow vanishes
    assert library.stored == []
    assert rung.tier_index == 1


async def test_correct_answer_advances_and_returns_next_rung():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    result = await runner.answer(run_id, tier_index=1, chosen=0)

    assert result["correct"] is True
    assert result["finished"] is False
    assert result["depth"] == 1
    assert result["next_rung"].tier_index == 2


async def test_wrong_answer_finishes_the_run_at_current_depth():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    result = await runner.answer(run_id, tier_index=1, chosen=3)

    assert result["correct"] is False
    assert result["finished"] is True
    assert result["depth"] == 0  # missed rung 1 -> climbed nothing
    assert result["next_rung"] is None


async def test_clearing_the_last_tier_finishes_the_run():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")
    for tier in range(1, 15):
        await runner.answer(run_id, tier_index=tier, chosen=0)

    result = await runner.answer(run_id, tier_index=15, chosen=0)

    assert result["finished"] is True
    assert result["depth"] == 15
    assert result["next_rung"] is None


async def test_materialize_budget_caps_generation_and_ends_the_run():
    """The cap is a ceiling, not a crash.

    A runaway run stops generating and finishes at its current depth. It does
    not 500 at the player — they still get a card for what they climbed.
    """
    materialize_calls = []
    runner = _runner(FakeLibrary(hit=_spec()), materialize_calls=materialize_calls)
    runner._budget = 4  # squeeze the cap so the test is fast
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    finished = False
    for tier in range(1, 16):
        result = await runner.answer(run_id, tier_index=tier, chosen=0)
        if result["finished"]:
            finished = True
            break

    assert finished, "run must terminate once the budget is spent"
    assert len(materialize_calls) <= 4, f"budget breached: {len(materialize_calls)} calls"


async def test_result_reports_depth_and_standing():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")
    await runner.answer(run_id, tier_index=1, chosen=3)

    result = await runner.result(run_id)

    assert result["topic"] == "DCF modeling"
    assert result["depth"] == 0
    assert result["standing"].kind == "first_climber"


async def test_failed_tier_is_skipped_and_the_run_continues():
    """The spec says a failed materialize skips the tier, not ends the run.

    This is the integration the buffer test cannot prove alone: the buffer
    returning None is only a *skip* if the Runner walks past it.
    """
    failed = {2}

    def flaky_materialize(spec, tier_index):
        if tier_index in failed:
            raise RuntimeError("tier 2 is cursed")
        return _rung(tier_index)

    runner = Runner(
        plan=lambda topic: _spec(topic),
        materialize=flaky_materialize,
        library=FakeLibrary(hit=_spec()),
        store=FakeRunStore(),
    )
    run_id, first = await runner.start("DCF modeling", player_id="p1")
    assert first.tier_index == 1

    result = await runner.answer(run_id, tier_index=1, chosen=0)

    assert result["finished"] is False  # run survives the dead tier
    assert result["next_rung"].tier_index == 3  # tier 2 skipped


async def test_run_ends_when_every_remaining_tier_fails():
    def always_fails_after_one(spec, tier_index):
        if tier_index > 1:
            raise RuntimeError("dead ladder")
        return _rung(tier_index)

    runner = Runner(
        plan=lambda topic: _spec(topic),
        materialize=always_fails_after_one,
        library=FakeLibrary(hit=_spec()),
        store=FakeRunStore(),
    )
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    result = await runner.answer(run_id, tier_index=1, chosen=0)

    assert result["finished"] is True
    assert result["depth"] == 1  # credited for what they actually climbed


async def test_run_ending_reaps_failed_background_prefetch_without_warning():
    """Task 7 follow-up: RungBuffer never evicted finished/failed tasks, so a
    tier that fails in the background after the run already ended left its
    exception unretrieved -> asyncio logs "Task exception was never
    retrieved" on stderr in production. The Runner must reap the buffer's
    in-flight/failed prefetch tasks when a run finishes.
    """
    import asyncio
    import gc

    def flaky_materialize(spec, tier_index):
        if tier_index == 2:
            raise RuntimeError("tier 2 is cursed")
        return _rung(tier_index)

    runner = Runner(
        plan=lambda topic: _spec(topic),
        materialize=flaky_materialize,
        library=FakeLibrary(hit=_spec()),
        store=FakeRunStore(),
    )
    run_id, _ = await runner.start("DCF modeling", player_id="p1")
    # start() -> reach(1) also kicked off background prefetch for tiers 2 and
    # 3 (BUFFER_AHEAD=2). Tier 2's materialize raises. The player busts on
    # tier 1 below, before tier 2 is ever played, so nothing would normally
    # retrieve that background exception.

    loop = asyncio.get_running_loop()
    unhandled = []
    previous_handler = loop.get_exception_handler()
    loop.set_exception_handler(lambda loop, context: unhandled.append(context))
    try:
        result = await runner.answer(run_id, tier_index=1, chosen=3)  # wrong -> finishes
        assert result["finished"] is True

        # The failed tier-2 task is referenced only through a reference cycle
        # (Task -> generate() closure -> Runner -> Runner._runs -> run ->
        # run.buffer -> its _tasks dict -> the Task). Dropping our local
        # reference and forcing a cycle collection is what actually finalizes
        # it while the loop is still running, which is when a missing
        # drain() would surface as "Task exception was never retrieved".
        del runner
        gc.collect()
        await asyncio.sleep(0)
        gc.collect()
    finally:
        loop.set_exception_handler(previous_handler)

    assert unhandled == [], f"unretrieved task exception(s): {unhandled}"


async def test_mid_ladder_timeout_ends_the_run_gracefully_instead_of_raising():
    """RungBuffer.get() RAISES RungTimeout (unlike the None/skip path above)
    when a tier takes too long. _next_playable lets it propagate; answer()
    must catch it and finish the run at current depth -- never let it leak
    out as an unhandled exception (that would be an unhandled 500). This was
    previously untested: delete the `except RungTimeout` in answer() and
    every other runner test still passes.

    The Runner builds its own RungBuffer internally with the production
    RUNG_WAIT_SECONDS (3.0s) -- too slow for a test, and we're told not to
    add a constructor knob just to shrink it. So instead we reach into the
    already-constructed buffer for *this run* (same technique the budget
    test above uses on `runner._budget`) and shrink its wait cap after
    start() succeeds for tier 1. Tier 2's materialize then really does sleep
    past that cap in a background thread, so buffer.get(2) hits the real
    asyncio.wait_for timeout and raises a genuine RungTimeout -- nothing
    here is mocked or faked.
    """
    import time

    def slow_on_tier_two(spec, tier_index):
        if tier_index == 2:
            time.sleep(0.3)  # sleeps past the shrunk wait cap below
        return _rung(tier_index)

    runner = Runner(
        plan=lambda topic: _spec(topic),
        materialize=slow_on_tier_two,
        library=FakeLibrary(hit=_spec()),
        store=FakeRunStore(),
    )
    run_id, first = await runner.start("DCF modeling", player_id="p1")
    assert first.tier_index == 1

    # Tier 2 (and 3) prefetch already started during start()'s reach(1).
    # Shrink this run's wait cap so answer()'s fetch of tier 2 times out in
    # ~50ms instead of the real 3s RUNG_WAIT_SECONDS.
    runner._runs[run_id].buffer._wait_seconds = 0.05

    result = await runner.answer(run_id, tier_index=1, chosen=0)

    assert result["finished"] is True
    assert result["depth"] == 1  # climbed tier 1 before the timeout


async def test_start_raises_on_first_rung_timeout_but_drains_buffer_first(monkeypatch):
    """Task 8 follow-up: start()'s error exits (rung is None, or first-rung
    RungTimeout) used to raise WITHOUT draining the buffer, even though
    reach(1) already kicked off background prefetch for tiers 2-3
    (BUFFER_AHEAD=2). If tier 1 times out, start() raises CurioError right
    away -- but tiers 2 and 3 are already running in the background. If one
    of them fails and nothing ever awaits it, asyncio logs "Task exception
    was never retrieved" on stderr. start() must drain before raising, same
    as _finish() already does on the answer() path.

    Note: the *other* error exit (every tier returns None) is not actually
    reachable in an unsafe state -- _next_playable's walk calls buffer.get()
    for every tier index up to tier_count before giving up, which already
    retrieves every task's result/exception along the way as it goes. The
    RungTimeout exit is the one that can genuinely leave background tasks
    stranded, since it stops the walk early while ahead-tasks are still in
    flight. This test exercises that exit.

    The wait cap is read by RungBuffer.get() the instant it builds its
    asyncio.wait_for(...) call, inside the same uninterrupted step as
    start()'s reach()+get() for tier 1 -- there is no `await` boundary in
    between where a test could reach in and shrink `_wait_seconds` after
    the fact (unlike the answer()-path test above, where tier 1 already
    succeeded and returned control before tier 2 is ever fetched). So
    instead of a timing trick, we monkeypatch `curio.runner.RungBuffer`
    (the name Runner.start() calls, not a change to runner.py itself) to a
    thin factory that forces a small wait_seconds; pytest's monkeypatch
    fixture restores the real class automatically after the test. No
    constructor knob was added to Runner and no production default changed.
    """
    import asyncio
    import gc
    import time

    import curio.runner as runner_module
    from curio.buffer import RungBuffer

    def fast_buffer(generate, tier_count, **kwargs):
        kwargs["wait_seconds"] = 0.05
        return RungBuffer(generate, tier_count, **kwargs)

    monkeypatch.setattr(runner_module, "RungBuffer", fast_buffer)

    def slow_then_flaky_materialize(spec, tier_index):
        if tier_index == 1:
            time.sleep(0.3)  # forces buffer.get(1) to genuinely time out
            return _rung(1)
        raise RuntimeError(f"tier {tier_index} is cursed")  # tiers 2, 3 fail in the background

    runner = Runner(
        plan=lambda topic: _spec(topic),
        materialize=slow_then_flaky_materialize,
        library=FakeLibrary(hit=_spec()),
        store=FakeRunStore(),
    )

    loop = asyncio.get_running_loop()
    unhandled = []
    previous_handler = loop.get_exception_handler()
    loop.set_exception_handler(lambda loop, context: unhandled.append(context))
    try:
        with pytest.raises(CurioError):
            await runner.start("DCF modeling", player_id="p1")

        del runner
        gc.collect()
        await asyncio.sleep(0)
        gc.collect()
    finally:
        loop.set_exception_handler(previous_handler)

    assert unhandled == [], f"unretrieved task exception(s): {unhandled}"
