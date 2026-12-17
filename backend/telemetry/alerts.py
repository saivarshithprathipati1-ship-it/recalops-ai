"""Durable, human-reviewed telemetry alert lifecycle."""

import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ALERT_SEVERITIES = {"Low", "Medium", "High", "Critical"}
ALERT_STATUSES = {"open", "acknowledged", "resolved"}


class AlertStore:
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path, timeout=10)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
                severity TEXT NOT NULL, message TEXT NOT NULL,
                created_at TEXT NOT NULL, status TEXT NOT NULL,
                payload TEXT NOT NULL, acknowledged_at TEXT
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS ix_alerts_fingerprint ON alerts(fingerprint)")
            db.commit()

    @staticmethod
    def _fingerprint(alert):
        stable = {"type": alert.get("type"), "severity": alert.get("severity", alert.get("priority")), "message": alert.get("message")}
        return hashlib.sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest()

    def create(self, alert):
        severity = str(alert.get("severity", alert.get("priority", "Medium"))).title()
        if severity not in ALERT_SEVERITIES:
            raise ValueError("Invalid alert severity")
        message = alert.get("message")
        if not isinstance(message, str) or not message.strip() or len(message) > 4000:
            raise ValueError("Invalid alert message")
        fingerprint = self._fingerprint({**alert, "severity": severity})
        with closing(sqlite3.connect(self.db_path, timeout=10)) as db, db:
            # Serialize check-and-insert to prevent duplicates from concurrent collectors.
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT alert_id FROM alerts WHERE fingerprint=? AND status != 'resolved'", (fingerprint,)).fetchone()
            if existing:
                return self.get(existing[0]), False
            alert_id = str(uuid4())
            created = datetime.now(timezone.utc).isoformat()
            db.execute("INSERT INTO alerts VALUES (?, ?, ?, ?, ?, 'open', ?, NULL)", (alert_id, fingerprint, severity, message.strip(), created, json.dumps(alert, allow_nan=False)))
            db.commit()
        return self.get(alert_id), True

    def get(self, alert_id):
        with closing(sqlite3.connect(self.db_path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM alerts WHERE alert_id=?", (alert_id,)).fetchone()
        return dict(row) if row else None

    def history(self, limit=100):
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Limit must be between 1 and 1000")
        with closing(sqlite3.connect(self.db_path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("SELECT * FROM alerts ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()]

    def acknowledge(self, alert_id):
        timestamp = datetime.now(timezone.utc).isoformat()
        with closing(sqlite3.connect(self.db_path, timeout=10)) as db, db:
            cursor = db.execute("UPDATE alerts SET status='acknowledged', acknowledged_at=? WHERE alert_id=? AND status='open'", (timestamp, alert_id))
            db.commit()
        return self.get(alert_id) if cursor.rowcount else None
