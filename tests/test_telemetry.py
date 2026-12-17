from unittest.mock import patch

import pytest

from flask import Flask

from backend.routes.telemetry import telemetry_bp

from backend.telemetry.storage import TelemetryStorage


@pytest.fixture
def sample_telemetry():

    return {
        "timestamp": "2026-12-17T14:00:00+00:00",

        "data_source": "synthetic_test",

        "system": {
            "process_count": 100
        },

        "metrics": {
            "cpu_usage": 25.0,
            "memory_usage": 50.0,
            "disk_usage": 60.0,
            "network_latency": None,
            "error_rate": None,
            "response_time": None,
            "active_connections": None,
            "request_count": None
        },

        "network": {
            "upload_kbps": 100.0,
            "download_kbps": 200.0
        },

        "ml_ready": False
    }


@pytest.fixture
def client(tmp_path):

    app = Flask(__name__)

    app.config["TESTING"] = True

    app.config["TELEMETRY_COLLECTION_ENABLED"] = True

    app.config["TELEMETRY_DB_PATH"] = (
        tmp_path / "test_telemetry.db"
    )

    app.register_blueprint(telemetry_bp)

    return app.test_client()


# Test 1: Store telemetry

def test_storage(tmp_path, sample_telemetry):

    storage = TelemetryStorage(
        tmp_path / "test.db"
    )

    assert storage.save(sample_telemetry) is True


# Test 2: Prevent duplicate observations

def test_duplicate_storage(
    tmp_path,
    sample_telemetry
):

    storage = TelemetryStorage(
        tmp_path / "test.db"
    )

    assert storage.save(sample_telemetry) is True

    assert storage.save(sample_telemetry) is False


# Test 3: Collect telemetry

def test_collect(client, sample_telemetry):

    with patch(
        "backend.routes.telemetry.TelemetryCollector.collect",
        return_value=sample_telemetry
    ):

        response = client.post(
            "/api/telemetry/collect"
        )

    assert response.status_code == 201

    assert response.get_json()["stored"] is True


# Test 4: Empty database

def test_empty_latest(client):

    response = client.get(
        "/api/telemetry/latest"
    )

    assert response.status_code == 404


# Test 5: Retrieve latest observation

def test_latest(client, sample_telemetry):

    with patch(
        "backend.routes.telemetry.TelemetryCollector.collect",
        return_value=sample_telemetry
    ):

        client.post("/api/telemetry/collect")

    response = client.get(
        "/api/telemetry/latest"
    )

    assert response.status_code == 200

    telemetry = response.get_json()["telemetry"]

    assert telemetry["metrics"]["cpu_usage"] == 25.0


# Test 6: Retrieve history

def test_history(client, sample_telemetry):

    with patch(
        "backend.routes.telemetry.TelemetryCollector.collect",
        return_value=sample_telemetry
    ):

        client.post("/api/telemetry/collect")

    response = client.get(
        "/api/telemetry/history?limit=10"
    )

    assert response.status_code == 200

    assert response.get_json()["total_records"] == 1


# Test 7: Invalid history limit

@pytest.mark.parametrize(
    "limit",
    ["0", "-1", "2000", "abc"]
)
def test_invalid_limit(client, limit):

    response = client.get(
        f"/api/telemetry/history?limit={limit}"
    )

    assert response.status_code == 400


# Test 8: Statistical summary

def test_summary(client, sample_telemetry):

    with patch(
        "backend.routes.telemetry.TelemetryCollector.collect",
        return_value=sample_telemetry
    ):

        client.post("/api/telemetry/collect")

    response = client.get(
        "/api/telemetry/summary"
    )

    assert response.status_code == 200

    summary = response.get_json()["summary"]

    assert summary["total_records"] == 1

    assert summary["average_cpu"] == 25.0


# Test 9: Collection failure

def test_collection_failure(client):

    with patch(
        "backend.routes.telemetry.TelemetryCollector.collect",
        side_effect=RuntimeError("Test failure")
    ):

        response = client.post(
            "/api/telemetry/collect"
        )

    assert response.status_code == 500


# Test 10: Disabled collection

def test_collection_disabled(client):

    client.application.config[
        "TELEMETRY_COLLECTION_ENABLED"
    ] = False

    response = client.post(
        "/api/telemetry/collect"
    )

    assert response.status_code == 403


# Test 11: Storage retention

def test_retention(tmp_path, sample_telemetry):

    storage = TelemetryStorage(
        tmp_path / "test.db"
    )

    for i in range(3):

        observation = {
            **sample_telemetry,
            "timestamp": (
                f"2026-12-17T14:0{i}:00+00:00"
            )
        }

        storage.save(observation)

    deleted = storage.prune(keep=2)

    assert deleted == 1

    assert len(storage.get_history()) == 2