import functools
import re
import uuid

from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from curio.config import EMBED_MODEL, LIBRARY_COSINE_THRESHOLD
from curio.models import LadderSpec

_WHITESPACE = re.compile(r"\s+")


def normalize_topic(topic: str) -> str:
    """Case-fold and collapse whitespace so trivial variants share a spec."""
    return _WHITESPACE.sub(" ", topic.strip().lower())


class Library:
    """Reuses LadderSpecs across players. Backed by a vector store."""

    def __init__(self, store, threshold: float = LIBRARY_COSINE_THRESHOLD):
        self._store = store
        self._threshold = threshold

    def lookup(self, topic: str) -> LadderSpec | None:
        normalized = normalize_topic(topic)
        for score, stored_normalized, spec in self._store.search(topic):
            if score < self._threshold:
                continue
            # Vector proximity is not identity. "DCF modeling" and "DCF for
            # banks" embed close but are different ladders. Require the
            # normalized text to match exactly before reusing.
            if stored_normalized != normalized:
                continue
            return spec
        return None

    def store(self, topic: str, spec: LadderSpec) -> None:
        self._store.upsert(normalize_topic(topic), spec)


COLLECTION = "ladder_specs"
# Must match EMBED_MODEL's output dimension. BAAI/bge-small-en-v1.5 is 384.
VECTOR_SIZE = 384


@functools.lru_cache(maxsize=1)
def _embedder() -> TextEmbedding:
    # Loaded once per process — construction downloads and initialises the
    # model, which is far too slow to do per request.
    return TextEmbedding(model_name=EMBED_MODEL)


def embed(text: str) -> list[float]:
    """Embed a normalized topic string. fastembed runs locally — no API call,
    so this stays out of the 30-second budget."""
    return next(iter(_embedder().embed([text]))).tolist()


class QdrantStore:
    """Qdrant-backed vector store. The embedder is injected so tests can fake it."""

    def __init__(self, client: QdrantClient, embed=embed):
        self._client = client
        self._embed = embed
        existing = {c.name for c in client.get_collections().collections}
        if COLLECTION not in existing:
            client.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
            )

    def upsert(self, normalized: str, spec: LadderSpec) -> None:
        # Deterministic ID so re-storing the same topic overwrites the same
        # point instead of accumulating duplicates across process restarts
        # (Python's string hashing is randomized per-process via PYTHONHASHSEED).
        point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, normalized))
        self._client.upsert(
            collection_name=COLLECTION,
            points=[
                PointStruct(
                    id=point_id,
                    vector=self._embed(normalized),
                    payload={"normalized": normalized, "spec": spec.model_dump_json()},
                )
            ],
        )

    def search(self, topic: str):
        response = self._client.query_points(
            collection_name=COLLECTION,
            query=self._embed(normalize_topic(topic)),
            limit=5,
        )
        return [
            (
                hit.score,
                hit.payload["normalized"],
                LadderSpec.model_validate_json(hit.payload["spec"]),
            )
            for hit in response.points
        ]
