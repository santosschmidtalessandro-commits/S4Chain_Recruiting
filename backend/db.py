"""Data access layer. All SQL statements are in this module."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS tender (id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS review (tender_id TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS review_log (
    id INTEGER PRIMARY KEY, tender_id TEXT NOT NULL, change TEXT NOT NULL, changed_at TEXT NOT NULL);
"""


@contextmanager
def connect():
    """One transaction: everything is saved, or nothing when there is an error."""
    path = os.environ.get("TENDER_DB") or Path(__file__).with_name("tenders.db")
    con = sqlite3.connect(path, timeout=10, isolation_level=None)
    try:
        con.executescript(SCHEMA)
        con.execute("BEGIN IMMEDIATE")
        yield con
        con.execute("COMMIT")
    finally:
        con.close()  # without COMMIT, SQLite undoes the changes


def merge(old, update):
    return {**old, **update, "scores": {**old.get("scores", {}), **update.get("scores", {})}}


def get_tenders():
    with connect() as con:
        return [json.loads(data) for (data,) in con.execute("SELECT data FROM tender ORDER BY rowid")]


def get_reviews():
    with connect() as con:
        return {id: json.loads(data) for id, data in con.execute("SELECT tender_id, data FROM review")}


def _review(con, tender_id):
    row = con.execute("SELECT data FROM review WHERE tender_id = ?", (tender_id,)).fetchone()
    return json.loads(row[0]) if row else None


def _write_review(con, tender_id, review):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    con.execute("INSERT OR REPLACE INTO review VALUES (?, ?, ?)", (tender_id, json.dumps(review), now))
    return now


def save_review(tender_id, update):
    """Changes only the fields in update. Returns the full review, or None for an unknown tender."""
    with connect() as con:
        if not con.execute("SELECT 1 FROM tender WHERE id = ?", (tender_id,)).fetchone():
            return None
        review = merge(_review(con, tender_id) or {}, update)
        now = _write_review(con, tender_id, review)
        con.execute("INSERT INTO review_log (tender_id, change, changed_at) VALUES (?, ?, ?)",
                    (tender_id, json.dumps(update), now))
        return review


def save_tenders(tenders):
    """Adds or updates tenders. Safe to run again.

    A changed tender gets a new notice number on TED. Its old numbers are in "versions".
    The old entry is removed and its review moves to the new number.
    """
    with connect() as con:
        stored = [json.loads(data) for (data,) in con.execute("SELECT data FROM tender")]
        outdated = {v["id"] for t in stored + tenders for v in t["versions"] if v["id"] != t["id"]}
        current = [t for t in tenders if t["id"] not in outdated]
        for t in current:
            con.execute("INSERT INTO tender VALUES (?, ?) ON CONFLICT (id) DO UPDATE SET data = excluded.data",
                        (t["id"], json.dumps(t, ensure_ascii=False)))
            for old_id in (v["id"] for v in t["versions"] if v["id"] != t["id"]):
                old_review = _review(con, old_id)
                if old_review:
                    _write_review(con, t["id"], merge(old_review, _review(con, t["id"]) or {}))
                    con.execute("DELETE FROM review WHERE tender_id = ?", (old_id,))
                    con.execute("UPDATE review_log SET tender_id = ? WHERE tender_id = ?", (t["id"], old_id))
                con.execute("DELETE FROM tender WHERE id = ?", (old_id,))
        return len(current)
