import sqlite3
from contextlib import closing
from pathlib import Path

from .schemas import SOURCES

PRIOR = (4.0, 1.0)  # mean 0.8


class ReliabilityStore:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = str(path)
        self._run("CREATE TABLE IF NOT EXISTS sources(source TEXT PRIMARY KEY, alpha REAL, beta REAL)")
        for s in SOURCES:
            self._run("INSERT OR IGNORE INTO sources VALUES(?,?,?)", (s, *PRIOR))

    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute(sql, args).fetchall()

    def get(self, source):
        rows = self._run("SELECT alpha, beta FROM sources WHERE source=?", (source,))
        a, b = rows[0] if rows else PRIOR
        return a / (a + b)

    def all(self):
        return {s: self.get(s) for s in SOURCES}

    def update(self, source, was_correct):
        col = "alpha" if was_correct else "beta"
        self._run(f"UPDATE sources SET {col} = {col} + 1 WHERE source=?", (source,))
