"""Actual SQLite/ML/HTTP integration, without contacts to cloud providers."""
from datetime import datetime, timedelta, timezone
import pytest

@pytest.fixture
def client(monkeypatch, tmp_path):
    from backend.app import create_app
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_AUTH_TOKEN="test-telemetry", TELEMETRY_DB_PATH=str(tmp_path / "telemetry.db"), TELEMETRY_COLLECTION_ENABLED=True)
    return app.test_client()

def test_full_workflow(client):
    assert client.get("/api/config").json["mode"] == "demo"
    assert client.get("/api/health").status_code == 200
    for page in ("/", "/pages/incidents.html", "/pages/log-analyzer.html", "/pages/ai-workspace.html", "/pages/memory-explorer.html", "/pages/ml-analytics.html", "/pages/settings.html", "/js/live.js"):
        with client.get(page) as response:
            assert response.status_code == 200, page
            assert response.get_data(), page
    log = "Synthetic PostgreSQL database connection pool exhausted, connection timeout."
    created = client.post("/api/incidents/", json={"title":"Synthetic E2E database leak","description":log,"severity":"high","service_name":"PostgreSQL"})
    assert created.status_code == 201, created.json
    id = created.json["incident"]["id"]
    path = f"/api/incidents/{id}"
    assert client.post(path+"/logs", json={"log_message":log,"log_level":"ERROR"}).status_code == 201
    now = datetime.now(timezone.utc).replace(second=0,microsecond=0)
    history = [{"timestamp":(now+timedelta(minutes=i-9)).isoformat(),"cpu_usage":40+i*5,"memory_usage":45+i*4,"disk_usage":50,"network_latency":40+i*10,"error_rate":1+i*2,"response_time":300+i*300,"active_connections":40+i*30,"request_count":500} for i in range(10)]
    response = client.post(path+"/analyze",json={"error_log":log,"metrics":history[-1],"metrics_history":history,"use_memory":True,"ongoing_failure":False})
    assert response.status_code == 201, response.json
    result = response.json["analysis"]
    assert all(v == "success" for v in result["module_status"].values()), result["module_status"]
    assert result["ai_provider"] == "local_rules"
    assert result["memory_provider"] == "local_demo"
    assert client.get(path+"/predictions").json["total_predictions"] == 1
    body={"root_cause":"Synthetic connection leak","resolution_steps":"Synthetic E2E: release connections using context managers","verified":True}
    assert client.post(path+"/resolutions",json=body).status_code == 403
    headers={"X-Verification-Token":"test-verification-token"}
    resolved=client.post(path+"/resolutions",json=body,headers=headers)
    assert resolved.status_code == 201, resolved.json
    rid=resolved.json["resolution"]["id"]
    feedback_path=path+f"/resolutions/{rid}/learn"
    feedback={"successful":True,"engineer_notes":"Synthetic integration test","synthetic":True}
    response=client.post(feedback_path,json=feedback,headers=headers)
    assert response.status_code==200, response.json
    assert response.json["duplicate"] is False
    assert client.post(feedback_path,json=feedback,headers=headers).json["duplicate"] is True
    assert client.post(feedback_path,json={**feedback,"successful":False},headers=headers).status_code==409
    recalled=client.get("/api/memory/search?q=PostgreSQL+connection+leak",headers={"X-Telemetry-Token":"test-telemetry"})
    assert recalled.status_code==200 and any("Synthetic E2E" in m for m in recalled.json["memories"]), recalled.json
    assert client.put(path,json={"status":"resolved"}).status_code==200
    assert client.get(path).json["incident"]["status"]=="resolved"
    assert client.delete(path).status_code==200
    assert client.get(path).status_code==404

def test_analytics_telemetry_and_validation(client):
    h={"X-Telemetry-Token":"test-telemetry"}
    assert len(client.get("/api/ml/metrics").json["models"])==4
    assert client.get("/api/memory/search?q=database").status_code==401
    assert client.post("/api/incidents/",json={}).status_code==400
    assert client.post("/api/telemetry/predict",headers=h,json={"history":[]}).status_code==400
    response=client.post("/api/telemetry/collect",headers=h,json={})
    assert response.status_code in (200,201), response.json
    assert client.get("/api/telemetry/latest",headers=h).status_code==200
    assert client.get("/api/telemetry/history",headers=h).json["total_records"]>=1

def test_invalid_incident_inputs(client):
    assert client.post("/api/incidents/",json={"title":"X","description":"test","severity":"not-valid"}).status_code==400
    assert client.post("/api/incidents/",json={"title":"X"*256,"description":"test"}).status_code==400

def test_cloud_retain_requires_confirmation(monkeypatch):
    from unittest.mock import MagicMock
    from backend.memory import hindsight_client
    monkeypatch.setenv("RECALLOPS_MODE","cloud")
    mock = MagicMock()
    provider=mock.__enter__.return_value
    monkeypatch.setattr(hindsight_client,"get_client",lambda:mock)
    provider.retain.return_value.success=False
    with pytest.raises(RuntimeError):
        hindsight_client.retain_incident("test","Synthetic content")
    provider.retain.return_value.success=True
    assert hindsight_client.retain_incident("test","Synthetic content") is True
