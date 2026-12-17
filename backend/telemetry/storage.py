import json
import sqlite3

from pathlib import Path
from contextlib import closing


ROOT_DIR = Path(__file__).resolve().parents[2]

DB_PATH = ROOT_DIR / "data" / "telemetry.db"


class TelemetryStorage:

    def __init__(self, db_path=DB_PATH):

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize_database()

    # Connect to local database

    def connect(self):

        connection = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row

        return connection

    # Create telemetry table

    def initialize_database(self):

        with closing(self.connect()) as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL UNIQUE,
                    cpu_usage REAL NOT NULL,
                    memory_usage REAL NOT NULL,
                    disk_usage REAL NOT NULL,
                    upload_kbps REAL NOT NULL,
                    download_kbps REAL NOT NULL,
                    process_count INTEGER NOT NULL,
                    payload TEXT NOT NULL
                )
            """)

            connection.commit()

    # Store a telemetry observation

    def save(self, telemetry):

        metrics = telemetry["metrics"]

        network = telemetry["network"]

        system = telemetry["system"]

        with closing(self.connect()) as connection:

            cursor = connection.execute("""
                INSERT INTO telemetry (
                    timestamp,
                    cpu_usage,
                    memory_usage,
                    disk_usage,
                    upload_kbps,
                    download_kbps,
                    process_count,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(timestamp) DO NOTHING
            """, (
                telemetry["timestamp"],
                metrics["cpu_usage"],
                metrics["memory_usage"],
                metrics["disk_usage"],
                network["upload_kbps"],
                network["download_kbps"],
                system["process_count"],
                json.dumps(telemetry, allow_nan=False)
            ))

            inserted = cursor.rowcount == 1

            connection.commit()

        return inserted

    # Retrieve most recent observation

    def get_latest(self):

        with closing(self.connect()) as connection:

            row = connection.execute("""
                SELECT payload
                FROM telemetry
                ORDER BY id DESC
                LIMIT 1
            """).fetchone()

        if row is None:

            return None

        return json.loads(row["payload"])

    # Retrieve historical observations

    def get_history(self, limit=60):

        if type(limit) is not int:

            raise ValueError("Limit must be an integer.")

        if not 1 <= limit <= 1440:

            raise ValueError(
                "Limit must be between 1 and 1440."
            )

        with closing(self.connect()) as connection:

            rows = connection.execute("""
                SELECT payload
                FROM telemetry
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

        return [
            json.loads(row["payload"])
            for row in reversed(rows)
        ]

    # Calculate historical statistics

    def get_summary(self):

        with closing(self.connect()) as connection:

            row = connection.execute("""
                SELECT
                    COUNT(*) AS total_records,
                    AVG(cpu_usage) AS average_cpu,
                    MAX(cpu_usage) AS peak_cpu,
                    AVG(memory_usage) AS average_memory,
                    MAX(memory_usage) AS peak_memory,
                    AVG(disk_usage) AS average_disk,
                    MAX(disk_usage) AS peak_disk,
                    AVG(upload_kbps) AS average_upload,
                    AVG(download_kbps) AS average_download
                FROM telemetry
            """).fetchone()

        return {
            key: round(value, 2)
            if isinstance(value, float)
            else value
            for key, value in dict(row).items()
        }

    # Limit stored historical records

    def prune(self, keep=10080):

        if type(keep) is not int or keep < 1:

            raise ValueError("Invalid retention limit.")

        with closing(self.connect()) as connection:

            cursor = connection.execute("""
                DELETE FROM telemetry
                WHERE id NOT IN (
                    SELECT id
                    FROM telemetry
                    ORDER BY id DESC
                    LIMIT ?
                )
            """, (keep,))

            deleted = cursor.rowcount

            connection.commit()

        return deleted


if __name__ == "__main__":

    from backend.telemetry.collector import (
        TelemetryCollector
    )

    collector = TelemetryCollector()

    storage = TelemetryStorage()

    telemetry = collector.collect()

    stored = storage.save(telemetry)

    print("\nTelemetry stored:", stored)

    print("\nLatest observation:")

    print(json.dumps(
        storage.get_latest(),
        indent=4
    ))

    print("\nHistorical summary:")

    print(json.dumps(
        storage.get_summary(),
        indent=4
    ))