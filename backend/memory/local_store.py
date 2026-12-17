"""Persistent, deterministic demo memory. Not the Hindsight Cloud service."""
import os
import re
import sqlite3
from pathlib import Path

def _connect():
    path = Path(os.getenv("RECALLOPS_LOCAL_DB", Path(__file__).resolve().parents[2] / "data/recallops.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30)
    connection.execute("CREATE TABLE IF NOT EXISTS demo_memory (document_id TEXT PRIMARY KEY, content TEXT NOT NULL)")
    return connection

def retain(document_id, content):
    from contextlib import closing
    with closing(_connect()) as db, db:
        db.execute("INSERT INTO demo_memory VALUES (?, ?) ON CONFLICT(document_id) DO UPDATE SET content=excluded.content",
                   (document_id, content))
    return True

def recall(query):
    from contextlib import closing
    words = set(re.findall(r"[a-z0-9]{3,}", query.lower())) - {"the", "and", "for", "with", "from", "error"}
    with closing(_connect()) as db:
        rows = db.execute("SELECT content FROM demo_memory").fetchall()
    scored = [(len(words & set(re.findall(r"[a-z0-9]{3,}", row[0].lower()))), row[0]) for row in rows]
    return [content for score, content in sorted(scored, reverse=True) if score > 0][:10]
