"""Tiny visit history store used by the address-bar suggestions.

Deliberately plain SQLite: one table, one connection per call, no background
threads.  Only http(s) pages are recorded; local/new-tab pages and Chromium's
error pages are ignored.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

DB_PATH = Path.home() / ".azenium" / "history.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    url        TEXT PRIMARY KEY,
    title      TEXT NOT NULL DEFAULT '',
    visits     INTEGER NOT NULL DEFAULT 1,
    last_visit REAL NOT NULL
)
"""


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=2)
    conn.execute(_SCHEMA)
    return conn


def normalise(url: str) -> str | None:
    """Collapse fragments, keep the query, and reject non-web URLs."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    path = parts.path or "/"
    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


def record(url: str, title: str = "") -> None:
    clean = normalise(url)
    if not clean:
        return
    title = (title or "").strip()[:300]
    try:
        with _connect() as conn:
            conn.execute(
                """
                INSERT INTO history(url, title, visits, last_visit)
                VALUES (?, ?, 1, ?)
                ON CONFLICT(url) DO UPDATE SET
                    visits = visits + 1,
                    last_visit = excluded.last_visit,
                    title = CASE
                        WHEN excluded.title <> '' THEN excluded.title
                        ELSE history.title
                    END
                """,
                (clean, title, time.time()),
            )
    except sqlite3.Error:
        pass


def recent(limit: int = 300) -> list[dict]:
    try:
        with _connect() as conn:
            rows = conn.execute(
                "SELECT url, title, visits, last_visit FROM history "
                "ORDER BY last_visit DESC LIMIT ?",
                (limit,),
            ).fetchall()
    except sqlite3.Error:
        return []
    return [
        {"url": row[0], "title": row[1], "visits": row[2], "last_visit": row[3]}
        for row in rows
    ]


def clear() -> None:
    try:
        with _connect() as conn:
            conn.execute("DELETE FROM history")
    except sqlite3.Error:
        pass
