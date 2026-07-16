import psycopg

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id            UUID PRIMARY KEY,
    player_id     TEXT NOT NULL,
    topic         TEXT NOT NULL,
    normalized    TEXT NOT NULL,
    depth         INT  NOT NULL DEFAULT 0,
    finished      BOOL NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS runs_normalized_finished
    ON runs (normalized) WHERE finished;
CREATE INDEX IF NOT EXISTS runs_player_created ON runs (player_id, created_at);

CREATE TABLE IF NOT EXISTS answers (
    run_id      UUID NOT NULL REFERENCES runs(id),
    tier_index  INT  NOT NULL,
    chosen      INT  NOT NULL,
    correct     BOOL NOT NULL,
    answered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id, tier_index)
);
"""


def connect(dsn: str) -> psycopg.Connection:
    return psycopg.connect(dsn, autocommit=True)


def migrate(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA)


class PostgresRunStore:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def depths_for_topic(self, normalized: str) -> list[int]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT depth FROM runs WHERE normalized = %s AND finished",
                (normalized,),
            )
            return [row[0] for row in cur.fetchall()]

    def create_run(
        self, run_id: str, player_id: str, topic: str, normalized: str
    ) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                "INSERT INTO runs (id, player_id, topic, normalized) "
                "VALUES (%s, %s, %s, %s)",
                (run_id, player_id, topic, normalized),
            )

    def record_answer(
        self, run_id: str, tier_index: int, chosen: int, correct: bool
    ) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                "INSERT INTO answers (run_id, tier_index, chosen, correct) "
                "VALUES (%s, %s, %s, %s)",
                (run_id, tier_index, chosen, correct),
            )

    def finish_run(self, run_id: str, depth: int) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                "UPDATE runs SET depth = %s, finished = TRUE WHERE id = %s",
                (depth, run_id),
            )
