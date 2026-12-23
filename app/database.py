import json
import sqlite3
from contextlib import closing

from closet import Closet, Garment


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


def delete_garment(path, garment_id):
    with closing(sqlite3.connect(path)) as conn:
        with conn:
            cursor = conn.execute(
                "DELETE FROM garments WHERE id = ?",
                (garment_id,),
            )
        return cursor.rowcount > 0


def update_garment(path, garment_id, garment):
    with closing(sqlite3.connect(path)) as conn:
        with conn:
            cursor = conn.execute(
                """
                UPDATE garments
                SET name = ?, category = ?, color = ?, season = ?, modes = ?
                WHERE id = ?
                """,
                (
                    garment.name,
                    garment.category,
                    garment.color,
                    garment.season,
                    json.dumps(garment.modes),
                    garment_id,
                ),
            )
        return cursor.rowcount > 0


def all_garments(path):
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, name, category, color, season, modes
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
            garment_id=row["id"],
        )
        for row in rows
    ]


def load_closet(path):
    init_db(path)
    closet = Closet()
    for garment in all_garments(path):
        closet.add(garment)
    return closet


def import_json_closet(json_path, db_path):
    init_db(db_path)
    if all_garments(db_path):
        return 0

    closet = Closet.load(json_path)
    for garment in closet.garments:
        add_garment(db_path, garment)
    return len(closet.garments)