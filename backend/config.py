
import os
import secrets

from dotenv import load_dotenv

# Load environment variables from project root
load_dotenv()


class Config:
    # Flask configuration
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"

    # Telemetry is opt-in. Values are kept configurable so the Flask process
    # and the standalone worker use the same policy.
    TELEMETRY_COLLECTION_ENABLED = os.getenv(
        "TELEMETRY_COLLECTION_ENABLED", "True" if os.getenv("RECALLOPS_MODE", "demo") == "demo" else "False"
    ).lower() == "true"
    TELEMETRY_INTERVAL_SECONDS = float(
        os.getenv("TELEMETRY_INTERVAL_SECONDS", "60")
    )
    TELEMETRY_RETENTION_RECORDS = int(
        os.getenv("TELEMETRY_RETENTION_RECORDS", "10080")
    )
    TELEMETRY_DB_PATH = os.getenv("TELEMETRY_DB_PATH", "") or None
    TELEMETRY_AUTH_TOKEN = os.getenv("TELEMETRY_AUTH_TOKEN", "")
    TELEMETRY_LATENCY_TARGET = os.getenv("TELEMETRY_LATENCY_TARGET", "")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "")

    TESTING = False

    JSON_SORT_KEYS = False
