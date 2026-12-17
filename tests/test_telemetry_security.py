from backend.app import create_app


def test_telemetry_token_is_optional_by_default(tmp_path):
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_DB_PATH=str(tmp_path / "t.db"))
    assert app.test_client().get("/api/telemetry/history").status_code == 200


def test_telemetry_token_is_required_when_configured(tmp_path):
    app = create_app()
    app.config.update(TESTING=True, TELEMETRY_DB_PATH=str(tmp_path / "t.db"), TELEMETRY_AUTH_TOKEN="local-secret")
    client = app.test_client()
    assert client.get("/api/telemetry/history").status_code == 401
    assert client.get("/api/telemetry/history", headers={"X-Telemetry-Token": "local-secret"}).status_code == 200
