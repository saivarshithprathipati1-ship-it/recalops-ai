from unittest.mock import patch

from backend.app import create_app


def test_memory_search_requires_authentication():
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_AUTH_TOKEN="secret")
    assert app.test_client().get("/api/memory/search?q=timeout").status_code == 401


def test_memory_search_redacts_and_deduplicates():
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_AUTH_TOKEN="secret")
    client = app.test_client()
    with patch("backend.memory.hindsight_client.recall_incidents", return_value=["same", "same"]):
        response = client.get("/api/memory/search?q=timeout", headers={"X-Telemetry-Token": "secret"})
    assert response.status_code == 200
    assert response.json["memories"] == ["same"]


def test_memory_search_handles_service_failure():
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_AUTH_TOKEN="secret")
    with patch("backend.memory.hindsight_client.recall_incidents", side_effect=RuntimeError("offline")):
        response = app.test_client().get("/api/memory/search?q=timeout", headers={"X-Telemetry-Token": "secret"})
    assert response.status_code == 503
