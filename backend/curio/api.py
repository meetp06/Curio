import os
import uuid
from contextlib import asynccontextmanager

from fastapi import Cookie, FastAPI, HTTPException, Response
from pydantic import BaseModel
from qdrant_client import QdrantClient

from curio.db import PostgresRunStore, connect, migrate
from curio.errors import TopicRefused
from curio.library import Library, QdrantStore
from curio.materializer import materialize
from curio.models import Rung
from curio.planner import plan
from curio.providers import make_client
from curio.runner import Runner


class StartRequest(BaseModel):
    topic: str


class PublicRung(BaseModel):
    """A rung as the player may see it — no answer key."""

    tier_index: int
    stem: str
    options: list[str]

    @classmethod
    def of(cls, rung: Rung) -> "PublicRung":
        return cls(tier_index=rung.tier_index, stem=rung.stem, options=rung.options)


class AnswerRequest(BaseModel):
    tier_index: int
    chosen: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Wire the real Runner onto app.state at startup.

    This only runs when TestClient(app) is used as a context manager (`with
    TestClient(app) as client:`); a bare `TestClient(app)` never triggers it.
    Tests must inject a fake runner onto app.state.runner instead of relying
    on this — it constructs real Postgres/Qdrant/Anthropic clients and reads
    required env vars, none of which exist under test.
    """
    client = make_client()  # Groq or Anthropic per LLM_PROVIDER env var
    conn = connect(os.environ["DATABASE_URL"])
    migrate(conn)

    app.state.runner = Runner(
        plan=lambda topic: plan(topic, client=client),
        materialize=lambda spec, tier: materialize(spec, tier, client=client),
        library=Library(store=QdrantStore(QdrantClient(url=os.environ["QDRANT_URL"]))),
        store=PostgresRunStore(conn),
    )
    yield


app = FastAPI(title="Curio", lifespan=lifespan)


@app.post("/runs")
async def start_run(
    body: StartRequest,
    response: Response,
    player_id: str | None = Cookie(default=None),
):
    """Plan (or reuse) a ladder and return rung 1. This is the 30-second budget."""
    if player_id is None:
        player_id = str(uuid.uuid4())
        response.set_cookie(
            "player_id", player_id, max_age=60 * 60 * 24 * 365, httponly=True
        )

    try:
        run_id, rung = await app.state.runner.start(topic=body.topic, player_id=player_id)
    except TopicRefused:
        raise HTTPException(
            status_code=422,
            detail="Couldn't build a ladder for that topic. Try rephrasing it.",
        )

    return {"run_id": run_id, "rung": PublicRung.of(rung)}


@app.get("/runs/{run_id}/rung/{tier_index}")
async def get_rung(run_id: str, tier_index: int):
    rung = await app.state.runner.rung(run_id, tier_index)
    if rung is None:
        raise HTTPException(status_code=404, detail="Rung unavailable")
    return {"rung": PublicRung.of(rung)}


@app.post("/runs/{run_id}/answer")
async def answer(run_id: str, body: AnswerRequest):
    result = await app.state.runner.answer(run_id, body.tier_index, body.chosen)
    next_rung = result["next_rung"]
    return {
        **result,
        # The player just answered `tier_index`, so its correct_index/
        # explanation are fair to reveal now. next_rung is a DIFFERENT
        # question they have not played yet -- it must never carry its own
        # answer key to the client, so it goes out as a PublicRung, not the
        # raw Rung the Runner returns internally.
        "next_rung": PublicRung.of(next_rung) if next_rung is not None else None,
    }


@app.get("/runs/{run_id}")
async def get_result(run_id: str):
    result = await app.state.runner.result(run_id)
    return {
        "topic": result["topic"],
        "depth": result["depth"],
        "score": result["score"],
        "tier_count": result["tier_count"],
        "standing": {
            "kind": result["standing"].kind,
            "value": result["standing"].value,
        },
    }


@app.get("/runs/{run_id}/card.png")
async def get_card(run_id: str):
    from curio.card import render_card  # imported here; card is Task 10

    result = await app.state.runner.result(run_id)
    png = render_card(
        topic=result["topic"],
        depth=result["depth"],
        tier_count=result["tier_count"],
        standing=result["standing"],
    )
    # Immutable: a finished run's card never changes, and this URL is what
    # gets unfurled by every social platform that sees a share.
    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
