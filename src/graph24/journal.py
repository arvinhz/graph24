"""SQLite checkpoints isolate experiments and make completed Responses calls reusable."""

import hashlib
import json
import sqlite3
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from .provider import Reply
from .puzzles import Puzzle, puzzle_id
from .workflows import Method


class Journal:
    def __init__(self, db: sqlite3.Connection, config: dict):
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY, config TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS calls (
                puzzle TEXT, method TEXT, attempt INTEGER, prompt_hash TEXT, reply TEXT,
                PRIMARY KEY (puzzle, method, attempt)
            );
            CREATE TABLE IF NOT EXISTS trials (
                puzzle TEXT, method TEXT, payload TEXT, PRIMARY KEY (puzzle, method)
            );
        """)
        encoded = json.dumps(config, sort_keys=True)
        with db:
            db.execute("INSERT OR IGNORE INTO meta VALUES (1, ?)", (encoded,))
            if db.execute("SELECT config FROM meta WHERE id = 1").fetchone()[0] != encoded:
                raise ValueError(
                    "Run configuration or protocol changed. Select another run directory."
                )

    def ask(
        self, digits: Puzzle, method: Method, index: int, prompt: str, complete: Callable
    ) -> tuple[Reply, bool]:
        key = (puzzle_id(digits), method.value, index)
        digest = hashlib.sha256(prompt.encode()).hexdigest()
        # Hold the write reservation while issuing a call. A second worker then
        # replays the committed receipt instead of purchasing the same proposal.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute(
                "SELECT prompt_hash, reply FROM calls WHERE puzzle=? AND method=? AND attempt=?",
                key,
            ).fetchone()
            if row:
                if row[0] != digest:
                    raise ValueError("Checkpoint prompt differs from the current request.")
                return Reply(**json.loads(row[1])), True
            reply = complete(prompt)
            self.db.execute(
                "INSERT INTO calls VALUES (?,?,?,?,?)", (*key, digest, json.dumps(asdict(reply)))
            )
        return reply, False

    def rows(self) -> list[dict]:
        return [
            json.loads(row[0])
            for row in self.db.execute("SELECT payload FROM trials ORDER BY rowid")
        ]

    def save(self, record: dict) -> None:
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO trials VALUES (?,?,?)",
                (record["puzzle_id"], record["method"], json.dumps(record)),
            )


def read_progress(path: Path, config: dict) -> list[dict]:
    if not path.exists():
        return []
    from contextlib import closing

    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        expected = db.execute("SELECT config FROM meta WHERE id=1").fetchone()
        if not expected or json.loads(expected[0]) != config:
            raise ValueError(
                "Estimate and journal configurations differ. Select the matching run directory."
            )
        return [json.loads(row[0]) for row in db.execute("SELECT payload FROM trials")]
