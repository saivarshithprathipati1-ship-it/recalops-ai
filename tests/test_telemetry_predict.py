from datetime import datetime, timedelta, timezone

from backend.app import create_app


def test_telemetry_prediction_rejects_incomplete_history(tmp_path):
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_DB_PATH=str(tmp_path / "t.db"))
    response = app.test_client().post("/api/telemetry/predict", json={"history": []})
    assert response.status_code == 400
    assert response.json["inference"] == "skipped"


def test_telemetry_prediction_accepts_valid_window(tmp_path):
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_DB_PATH=str(tmp_path / "t.db"))
    start = datetime.now(timezone.utc).replace(microsecond=0)
    history = []
    for index in range(10):
        history.append({
            "timestamp": (start + timedelta(minutes=index)).isoformat(),
            "cpu_usage": 40, "memory_usage": 50, "disk_usage": 40,
            "network_latency": 40, "error_rate": 1, "response_time": 100,
            "active_connections": 2,
            "request_count": 10,
        })
    response = app.test_client().post("/api/telemetry/predict", json={"history": history})
    assert response.status_code == 200
    assert response.json["human_review_required"] is True
