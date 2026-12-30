from __future__ import annotations

import sqlite3
from contextlib import closing

import sqlite_vec


def test_extension_loads_and_searches() -> None:
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        assert conn.execute("SELECT vec_version()").fetchone() == ("v0.1.9",)

        conn.execute(
            "CREATE VIRTUAL TABLE v USING vec0("
            "id INTEGER PRIMARY KEY, embedding FLOAT[2] distance_metric=cosine)"
        )
        rows = [(1, [1.0, 0.0]), (2, [0.0, 1.0])]
        conn.executemany(
            "INSERT INTO v VALUES (?, ?)",
            [(key, sqlite_vec.serialize_float32(vector)) for key, vector in rows],
        )
        nearest = conn.execute(
            "SELECT id FROM v WHERE embedding MATCH ? AND k = 1",
            (sqlite_vec.serialize_float32([0.1, 0.9]),),
        ).fetchone()
        assert nearest == (2,)
