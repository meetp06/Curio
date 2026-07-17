import os

TIER_COUNT = 15

# Provider selection. Default "groq" so the project runs on Groq's free tier out
# of the box; set LLM_PROVIDER=anthropic to use Claude (paid, higher quality on
# the difficulty-ranking judgment the planner needs). Switching is env-only —
# no code change.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()

# Per-provider model IDs. The planner and materializer read PLANNER_MODEL /
# MATERIALIZER_MODEL, which resolve from the active provider below. gpt-oss-120b
# is Groq's strongest free reasoning model — the best free shot at the
# monotonicity eval gate.
_MODELS = {
    "anthropic": {"planner": "claude-opus-4-8", "materializer": "claude-opus-4-8"},
    "groq": {"planner": "openai/gpt-oss-120b", "materializer": "openai/gpt-oss-120b"},
}
if LLM_PROVIDER not in _MODELS:
    raise ValueError(f"LLM_PROVIDER must be one of {sorted(_MODELS)}, got {LLM_PROVIDER!r}")

PLANNER_MODEL = _MODELS[LLM_PROVIDER]["planner"]
MATERIALIZER_MODEL = _MODELS[LLM_PROVIDER]["materializer"]

# Groq's OpenAI-compatible endpoint. Only used when LLM_PROVIDER == "groq".
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")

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
