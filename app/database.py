import json
import sqlite3
from contextlib import closing

from closet import Garment


def init_db(path):
    with closing(sqlite3.connect(path)) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS garments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    color TEXT NOT NULL,
                    season TEXT NOT NULL,
                    modes TEXT NOT NULL
                )
                """
            )


def add_garment(path, garment):
    with closing(sqlite3.connect(path)) as conn:
        with conn:
            cursor = conn.execute(
                """
                INSERT INTO garments (name, category, color, season, modes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    garment.name,
                    garment.category,
                    garment.color,
                    garment.season,
                    json.dumps(garment.modes),
                ),
            )
        return cursor.lastrowid


def all_garments(path):
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT name, category, color, season, modes
            FROM garments
            ORDER BY id
            """
        ).fetchall()

    return [
        Garment(
            row["name"],
            row["category"],
            row["color"],
            row["season"],
            json.loads(row["modes"]),
        )
        for row in rows
    ]