import json

import pytest

from flask import Flask

from backend.routes.ml_analytics import (
    ml_analytics_bp
)


@pytest.fixture
def client(tmp_path):

    report_path = tmp_path / "ml_evaluation.json"

    report = {
        "data_source": "synthetic",
        "production_validated": False,
        "models": {
            "incident_classifier": {
                "accuracy": 100.0,
                "f1_score": 100.0
            }
        }
    }

    report_path.write_text(
        json.dumps(report),
        encoding="utf-8"
    )

    app = Flask(__name__)

    app.config["TESTING"] = True

    app.config["ML_REPORT_PATH"] = report_path

    app.register_blueprint(
        ml_analytics_bp
    )

    return app.test_client(), report_path


def test_all_model_metrics(client):

    api, _ = client

    response = api.get("/api/ml/metrics")

    assert response.status_code == 200

    assert "models" in response.get_json()


def test_individual_model(client):

    api, _ = client

    response = api.get(
        "/api/ml/metrics/incident_classifier"
    )

    assert response.status_code == 200

    assert response.get_json()["metrics"]["accuracy"] == 100.0


def test_invalid_model(client):

    api, _ = client

    response = api.get(
        "/api/ml/metrics/invalid_model"
    )

    assert response.status_code == 404


def test_missing_report(client):

    api, path = client

    path.unlink()

    response = api.get("/api/ml/metrics")

    assert response.status_code == 503


def test_invalid_report(client):

    api, path = client

    path.write_text(
        "invalid json",
        encoding="utf-8"
    )

    response = api.get("/api/ml/metrics")

    assert response.status_code == 500