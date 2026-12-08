"""Saves notes in a small SQLite database file (notes.db)."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "notes.db"


def _run(query: str, values: tuple = ()) -> list:
    connection = sqlite3.connect(DB_PATH)
    with connection:  # saves the changes automatically
        connection.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, text TEXT)")
        rows = connection.execute(query, values).fetchall()
    connection.close()
    return rows


def add(text: str) -> None:
    # The "?" keeps user text separate from the SQL (prevents SQL injection)
    _run("INSERT INTO notes (text) VALUES (?)", (text,))


def get_all() -> list[str]:
    return [row[0] for row in _run("SELECT text FROM notes ORDER BY id")]


def delete_all() -> None:
    _run("DELETE FROM notes")
