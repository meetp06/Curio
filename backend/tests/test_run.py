from curio.run import Standing, score_for, standing_for


class FakeRunStore:
    def __init__(self, depths: list[int]):
        self._depths = depths

    def depths_for_topic(self, topic: str) -> list[int]:
        return self._depths


def test_score_is_depth_reached():
    assert score_for(depth=12) == 12


def test_standing_is_first_climber_below_threshold():
    store = FakeRunStore([5, 9])
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.kind == "first_climber"
    assert standing.value is None


def test_standing_is_first_climber_below_threshold_at_nineteen():
    # 19 prior runs, one short of PERCENTILE_MIN_RUNS -> still first_climber
    store = FakeRunStore([3] * 19)
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.kind == "first_climber"
    assert standing.value is None


def test_standing_is_percentile_at_threshold():
    # 20 prior runs, all shallower than 12 -> beat 100%
    store = FakeRunStore([3] * 20)
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.kind == "percentile"
    assert standing.value == 100


def test_percentile_counts_strictly_shallower_runs():
    # 10 shallower, 10 deeper -> beat 50%
    store = FakeRunStore([3] * 10 + [14] * 10)
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.kind == "percentile"
    assert standing.value == 50


def test_percentile_ties_do_not_count_as_beaten():
    store = FakeRunStore([12] * 20)
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.value == 0
