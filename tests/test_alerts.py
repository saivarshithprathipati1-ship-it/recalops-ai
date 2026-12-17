from backend.telemetry.alerts import AlertStore


def test_alert_deduplication_and_acknowledgement(tmp_path):
    store = AlertStore(tmp_path / "alerts.db")
    payload = {"type": "ANOMALY", "severity": "High", "message": "CPU anomaly"}
    first, created = store.create(payload)
    second, duplicate = store.create(payload)
    assert created is True
    assert duplicate is False
    assert first["alert_id"] == second["alert_id"]
    acknowledged = store.acknowledge(first["alert_id"])
    assert acknowledged["status"] == "acknowledged"
