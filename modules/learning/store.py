# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/learning/store.py - Remember each simulated day in SQLite
# ------------------------------------------------------------

"""Remember each simulated day in a small SQLite file.

The file is created the first time it is opened. The app gitignores
data/agent_history.db so local practice days are not committed.
Pass a different path in tests.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from modules.paths import project_root

DEFAULT_DB = "data/agent_history.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS days (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    label TEXT NOT NULL,
    n_orders INTEGER NOT NULL,
    n_late INTEGER NOT NULL,
    tree_accuracy REAL,
    nb_accuracy REAL,
    rows_after INTEGER
);
CREATE TABLE IF NOT EXISTS outcomes (
    day_id INTEGER NOT NULL,
    order_id TEXT,
    area TEXT,
    late INTEGER NOT NULL,
    p_late REAL
);
"""


def connect(path: str | None = None) -> sqlite3.Connection:
    """Open the database and create the tables if this is the first run."""
    file_path = _resolve(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(file_path)
    connection.executescript(_SCHEMA)
    return connection


def save_day(
    outcomes,
    scores: dict,
    label: str = "simulated day",
    path: str | None = None,
) -> int:
    """Append one day. Returns the new day id."""
    connection = connect(path)
    try:
        late_flags = [int(value) for value in outcomes["late"].tolist()]
        created = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor = connection.execute(
            """
            INSERT INTO days (created_at, label, n_orders, n_late, tree_accuracy, nb_accuracy, rows_after)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                created,
                label,
                len(late_flags),
                sum(late_flags),
                scores.get("tree"),
                scores.get("nb"),
                scores.get("rows"),
            ),
        )
        day_id = int(cursor.lastrowid)
        for row in outcomes.itertuples(index=False):
            probability = getattr(row, "p_late", None)
            connection.execute(
                "INSERT INTO outcomes (day_id, order_id, area, late, p_late) VALUES (?, ?, ?, ?, ?)",
                (
                    day_id,
                    getattr(row, "order_id", ""),
                    getattr(row, "area", ""),
                    int(row.late),
                    probability,
                ),
            )
        connection.commit()
        return day_id
    finally:
        connection.close()


def list_days(path: str | None = None) -> list[dict]:
    """Every stored day, oldest first."""
    connection = connect(path)
    try:
        rows = connection.execute("""
            SELECT id, created_at, label, n_orders, n_late, tree_accuracy, nb_accuracy, rows_after
            FROM days ORDER BY id
            """).fetchall()
    finally:
        connection.close()
    keys = [
        "id",
        "created_at",
        "label",
        "n_orders",
        "n_late",
        "tree_accuracy",
        "nb_accuracy",
        "rows_after",
    ]
    return [dict(zip(keys, row)) for row in rows]


def reset_history(path: str | None = None) -> None:
    """Delete every stored day. The empty file stays so the next run can write."""
    connection = connect(path)
    try:
        connection.execute("DELETE FROM outcomes")
        connection.execute("DELETE FROM days")
        connection.commit()
    finally:
        connection.close()


def _resolve(path: str | None) -> Path:
    if path:
        return Path(path)
    return project_root() / DEFAULT_DB
