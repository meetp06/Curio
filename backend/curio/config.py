TIER_COUNT = 15

PLANNER_MODEL = "claude-opus-4-8"
MATERIALIZER_MODEL = "claude-opus-4-8"

MAX_TOKENS = 16000

# Buffer: materialize N+2 when the player reaches N.
BUFFER_AHEAD = 2
# Hard cap on waiting for an in-flight rung before ending the run.
RUNG_WAIT_SECONDS = 3.0

# Percentile is fabricated below this many runs on a topic — show
# first-climber framing instead.
PERCENTILE_MIN_RUNS = 20

# Start strict. Loosen only while eval correctness holds.
# A false reuse is worse than a cache miss.
LIBRARY_COSINE_THRESHOLD = 0.95

# Local embedding model for topic similarity. Runs in-process via fastembed —
# no API call, so it stays out of the 30-second budget. Output is 384-dim;
# VECTOR_SIZE in library.py must match.
EMBED_MODEL = "BAAI/bge-small-en-v1.5"

# Hard ceiling on materialize calls per run. TIER_COUNT plus a small retry
# allowance. A runaway loop should hit a ceiling, not your card.
MAX_MATERIALIZE_PER_RUN = 20
