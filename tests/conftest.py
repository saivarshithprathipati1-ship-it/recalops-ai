import os
import tempfile
from pathlib import Path


# Use isolated test configuration.
# Never connect unit tests to production services.

_test_dir = Path(tempfile.mkdtemp(prefix="recallops-tests-"))
os.environ.update({
    # Test database configuration
    "RECALLOPS_MODE": "demo",
    "RECALLOPS_LOCAL_DB": str(_test_dir / "test.db"),
    "HOST": "127.0.0.1",
    "PORT": "1",
    "DATABASE": "recallops_test",
    "USER": "test_user",
    "PASSWORD": "test_password",

    # Test Hindsight configuration
    "HINDSIGHT_API_URL": "http://127.0.0.1:1",
    "HINDSIGHT_API_KEY": "test-hindsight-key",
    "HINDSIGHT_BANK_ID": "recallops-test",

    # Test Groq configuration
    "GROQ_API_KEY": "test-groq-key",
    "GROQ_MODEL": "test-model",

    # Test security configuration
    "SECRET_KEY": "test-secret-key",
    "FEEDBACK_VERIFICATION_TOKEN": "test-verification-token",
    "FLASK_DEBUG": "False",
    "TELEMETRY_AUTH_TOKEN": "",
    "TELEMETRY_DB_PATH": str(_test_dir / "telemetry.db"),
    "TELEMETRY_COLLECTION_ENABLED": "True",
    "TELEMETRY_LATENCY_TARGET": "",
    "CORS_ORIGINS": ""
})

# Dispose the pooled SQLite connections before removing the isolated test database.
# Python 3.13 reports unclosed SQLite Connection objects as ResourceWarning.
import pytest
import shutil

@pytest.fixture(scope="session", autouse=True)
def dispose_test_database():
    yield
    from backend.database import engine
    engine.dispose()
    shutil.rmtree(_test_dir, ignore_errors=True)
