"""Regression coverage for final release fixes and independent low-level behavior."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch, MagicMock

from backend.telemetry.alerts import AlertStore


def test_alert_connections_closed(tmp_path, monkeypatch):
    import backend.telemetry.alerts as alerts
    real_connect = sqlite3.connect
    connections = []
    def connect(*args, **kwargs):
        conn = real_connect(*args, **kwargs)
        connections.append(conn)
        return conn
    monkeypatch.setattr(alerts.sqlite3, "connect", connect)
    store = AlertStore(tmp_path / "alerts.db")
    row, created = store.create({"message": "Synthetic test", "severity": "High"})
    assert created
    assert store.get(row["alert_id"])
    assert store.history()
    assert store.acknowledge(row["alert_id"])
    for conn in connections:
        try:
            conn.execute("SELECT 1")
        except sqlite3.ProgrammingError:
            continue
        raise AssertionError("Alert database connection left open")


def test_concurrent_duplicate_alert(tmp_path):
    store = AlertStore(tmp_path / "alerts.db")
    with ThreadPoolExecutor(max_workers=6) as executor:
        results = list(executor.map(lambda _: store.create({"message": "Synthetic duplicate", "severity": "High"}), range(12)))
    assert sum(created for _, created in results) == 1
    assert len({row["alert_id"] for row, _ in results}) == 1


def test_response_headers():
    from backend.app import create_app
    response = create_app().test_client().get("/api/config")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_orchestrator_deduplicates_and_marks_review():
    from backend.agents import orchestrator
    with patch.object(orchestrator, "recall_incidents", return_value=["one", "one", "two"]) as recall, patch.object(orchestrator, "analyze_incident", return_value={"summary": "synthetic"}) as analyze:
        result = orchestrator.process_incident("synthetic test")
        recall.assert_called_once_with("synthetic test")
        analyze.assert_called_once_with(error_log="synthetic test", memories=["one", "two"])
        assert result["memory_count"] == 2
        assert result["requires_human_review"] is True


def test_orchestrator_memory_disabled():
    from backend.agents import orchestrator
    with patch.object(orchestrator, "recall_incidents") as recall, patch.object(orchestrator, "analyze_incident", return_value={}):
        assert orchestrator.process_incident("synthetic", use_memory=False)["memory_count"] == 0
        recall.assert_not_called()

import pytest
import uuid
import json


@pytest.fixture
def api_client():
    from backend.app import create_app
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


@pytest.fixture
def record(api_client):
    response = api_client.post("/api/incidents/", json={"title": "Synthetic boundary test", "description": "Test payload"})
    assert response.status_code == 201
    path = "/api/incidents/" + response.json["incident"]["id"]
    yield path
    api_client.delete(path)


@pytest.mark.parametrize("method,suffix", [
    ("GET", ""), ("PUT", ""), ("DELETE", ""), ("GET", "/logs"),
    ("POST", "/logs"), ("POST", "/predictions"), ("GET", "/predictions"),
    ("POST", "/analyze"),
])
def test_invalid_incident_identifiers(api_client, method, suffix):
    assert api_client.open("/api/incidents/not-a-uuid"+suffix, method=method, json={} if method != "GET" else None).status_code == 400


@pytest.mark.parametrize("method,suffix,payload", [
    ("GET", "", None), ("PUT", "", {"status": "open"}), ("DELETE", "", None),
    ("GET", "/logs", None), ("POST", "/logs", {"log_message": "test"}),
    ("POST", "/predictions", {}), ("GET", "/predictions", None),
    ("POST", "/analyze", {"error_log": "test"}),
])
def test_missing_incident(api_client, method, suffix, payload):
    path = "/api/incidents/"+str(uuid.uuid4())+suffix
    assert api_client.open(path, method=method, json=payload).status_code == 404


@pytest.mark.parametrize("data", [None, {}, [], {"log_message": ""}, {"log_message": "x"*20001}, {"log_message": "ok", "log_level": "invalid"}, {"log_message": "ok", "source": 1}])
def test_invalid_log_payload(api_client, record, data):
    assert api_client.post(record+"/logs", json=data).status_code == 400


@pytest.mark.parametrize("data", [[], {"confidence": True}, {"confidence": "bad"}, {"confidence": -0.1}, {"confidence": 1.1}, {"predicted_category": []}, {"predicted_severity": "x"*21}, {"model_name": ""}, {"prediction_details": "bad"}])
def test_invalid_prediction_payload(api_client, record, data):
    assert api_client.post(record+"/predictions", json=data).status_code == 400


def test_manual_prediction_persisted(api_client, record):
    response = api_client.post(record+"/predictions", json={"confidence": .8, "model_name": "synthetic", "prediction_details": {"test": True}})
    assert response.status_code == 201
    assert response.json["prediction"]["confidence"] == .8
    assert api_client.get(record+"/predictions").json["total_predictions"] == 1


@pytest.mark.parametrize("data", [[], {}, {"error_log":"x"*20001}, {"error_log":"x","use_memory":1}, {"error_log":"x","ongoing_failure":1}, {"error_log":"x","metrics":[]}, {"error_log":"x","metrics_history":{}}, {"error_log":"x","metrics_history":[]}])
def test_invalid_analysis_payload(api_client, record, data):
    assert api_client.post(record+"/analyze", json=data).status_code == 400


@pytest.mark.parametrize("data", [[], {}, {"title":""}, {"status":"invalid"}, {"reported_by":"bad"}, {"reported_by": str(uuid.uuid4())}])
def test_invalid_update_payload(api_client, record, data):
    assert api_client.put(record,json=data).status_code == 400


def test_cloud_adapters_mocked(monkeypatch):
    from backend.agents import incident_agent
    from backend.memory import hindsight_client
    from backend.agents.local_diagnostics import diagnose
    monkeypatch.setenv("RECALLOPS_MODE", "cloud")
    raw = json.dumps(diagnose("synthetic postgres timeout", []))
    with patch.object(incident_agent, "Groq") as groq:
        client = groq.return_value.__enter__.return_value
        completion = client.chat.completions.create.return_value
        completion.choices = [MagicMock(message=MagicMock(content=raw))]
        assert incident_agent.analyze_incident("synthetic test")["requires_human_review"]
        completion.choices = []
        with pytest.raises(ValueError, match="invalid JSON"):
            incident_agent.analyze_incident("synthetic test")
    with patch.object(hindsight_client, "get_client") as factory:
        client = factory.return_value.__enter__.return_value
        client.recall.return_value.results = [MagicMock(text="synthetic memory")]
        assert hindsight_client.recall_incidents("query") == ["synthetic memory"]
        client.reflect.return_value.text = "synthetic answer"
        assert hindsight_client.reflect_incidents("query") == "synthetic answer"


def test_evaluation_models_from_artifacts(tmp_path, monkeypatch):
    from backend.ml import evaluation
    monkeypatch.setattr(evaluation, "REPORT_PATH", tmp_path/"evaluation.json")
    result = evaluation.evaluate_all_models()
    assert len(result["models"]) == 4
    assert all(0 <= model["f1_score"] <= 100 for model in result["models"].values())
    assert (tmp_path/"evaluation.json").exists()


def test_telemetry_missing_fields_match_measurements(monkeypatch):
    from backend.telemetry.collector import TelemetryCollector
    collector = TelemetryCollector(request_metrics=MagicMock())
    collector.request_metrics.snapshot.return_value={"request_count":0,"error_rate":0,"response_time_ms":0}
    monkeypatch.setattr(collector, "_measure_latency",lambda:10)
    report=collector.collect(.1)
    assert report["missing_ml_metrics"] == ["active_connections"]
    assert not report["ml_ready"]


@pytest.mark.parametrize("interval,retention",[(0,1),(float("inf"),1),(1,0),(1,False)])
def test_worker_rejects_bad_settings(monkeypatch,interval,retention):
    from backend.telemetry import worker
    monkeypatch.setattr(worker.Config,"TELEMETRY_COLLECTION_ENABLED",True)
    with pytest.raises(ValueError):
        worker.run(interval,retention)


def test_worker_stops_after_collection(monkeypatch):
    from backend.telemetry import worker
    monkeypatch.setattr(worker.Config,"TELEMETRY_COLLECTION_ENABLED",True)
    handlers={}
    monkeypatch.setattr(worker.signal,"signal",lambda sig, fn: handlers.update({sig:fn}))
    monkeypatch.setattr(worker.time,"sleep",lambda _:handlers[worker.signal.SIGINT]())
    with patch.object(worker,"TelemetryStorage") as storage, patch.object(worker,"TelemetryCollector") as collector:
        worker.run(1,10)
        storage.return_value.save.assert_called_once_with(collector.return_value.collect.return_value)
        storage.return_value.prune.assert_called_once_with(10)
