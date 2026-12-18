"""Intentionally incomplete: no incident CRUD or history yet."""

import sqlite3
from contextlib import closing


# Create the starter incidents table if needed.
def initialize(path: str) -> None:
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.execute(
                'CREATE TABLE IF NOT EXISTS incidents (id INTEGER PRIMARY KEY, title TEXT)'
            )
