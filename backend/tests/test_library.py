from curio.library import Library, normalize_topic
from curio.models import LadderSpec, Tier


def _spec(topic):
    return LadderSpec(
        topic=topic, tiers=[Tier(index=i, focus=f"f{i}") for i in range(1, 16)]
    )


class FakeVectorStore:
    """In-memory stand-in for Qdrant. Returns queued hits."""

    def __init__(self):
        self.records: list[tuple[str, LadderSpec]] = []
        self.next_score = 1.0

    def upsert(self, normalized: str, spec: LadderSpec) -> None:
        self.records.append((normalized, spec))

    def search(self, topic: str):
        if not self.records:
            return []
        normalized, spec = self.records[0]
        return [(self.next_score, normalized, spec)]


def test_normalize_topic_is_case_and_space_insensitive():
    assert normalize_topic("  DCF   Modeling ") == normalize_topic("dcf modeling")


def test_lookup_returns_none_on_empty_library():
    lib = Library(store=FakeVectorStore())
    assert lib.lookup("DCF modeling") is None


def test_lookup_returns_spec_on_strong_match():
    store = FakeVectorStore()
    lib = Library(store=store)
    lib.store("DCF modeling", _spec("DCF modeling"))
    store.next_score = 0.99
    assert lib.lookup("dcf modeling").topic == "DCF modeling"


def test_lookup_rejects_below_threshold():
    store = FakeVectorStore()
    lib = Library(store=store)
    lib.store("DCF modeling", _spec("DCF modeling"))
    store.next_score = 0.80
    assert lib.lookup("DCF for banks") is None


def test_lookup_rejects_below_threshold_even_with_exact_text_match():
    # Isolates the cosine-threshold guard: normalized text matches exactly
    # (so the text guard can't be the one rejecting), but the score is below
    # threshold. Only the threshold check can produce None here.
    store = FakeVectorStore()
    lib = Library(store=store)
    lib.store("DCF modeling", _spec("DCF modeling"))
    store.next_score = 0.80
    assert lib.lookup("DCF modeling") is None


def test_lookup_rejects_high_score_when_normalized_text_differs():
    # The dangerous case: "DCF" embeds close to "DCF for banks" but serving
    # the banks ladder for a plain DCF request is subtly wrong.
    store = FakeVectorStore()
    lib = Library(store=store)
    lib.store("DCF for banks", _spec("DCF for banks"))
    store.next_score = 0.97
    assert lib.lookup("DCF modeling") is None
