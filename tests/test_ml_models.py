import pytest
from pathlib import Path

from backend.ml.incident_classifier import predict_incident
from backend.ml.anomaly_detection import detect_anomaly
from backend.ml.severity_predictor import predict_severity
from backend.ml.failure_predictor import predict_failure


MODEL_DIR = (
    Path(__file__).resolve().parents[1]
    / "backend"
    / "ml"
    / "saved_models"
)


@pytest.fixture
def normal_metrics():

    return {
        "cpu_usage": 35,
        "memory_usage": 45,
        "disk_usage": 50,
        "network_latency": 40,
        "error_rate": 0.5,
        "response_time": 250,
        "active_connections": 40,
        "request_count": 500
    }


@pytest.fixture
def abnormal_metrics():

    return {
        "cpu_usage": 98,
        "memory_usage": 97,
        "disk_usage": 96,
        "network_latency": 1800,
        "error_rate": 65,
        "response_time": 5000,
        "active_connections": 900,
        "request_count": 3000
    }


@pytest.fixture
def metrics_history(normal_metrics):

    return [
        {
            **normal_metrics,
            "cpu_usage": 40 + i * 5,
            "memory_usage": 45 + i * 4,
            "error_rate": 1 + i * 2,
            "response_time": 300 + i * 300
        }
        for i in range(10)
    ]


# TESTS 1-4: Verify saved model files

@pytest.mark.parametrize(
    "filename",
    [
        "incident_classifier.joblib",
        "anomaly_detector.joblib",
        "severity_predictor.joblib",
        "failure_predictor.joblib"
    ]
)
def test_model_exists(filename):

    path = MODEL_DIR / filename

    assert path.is_file()
    assert path.stat().st_size > 0


# TEST 5: Incident classification

def test_incident_classification():

    result = predict_incident(
        "PostgreSQL connection pool exhausted. "
        "Database connection timeout."
    )

    assert result["incident_type"] in {
        "Normal",
        "CPU Overload",
        "Memory Leak",
        "Disk Failure",
        "Network Failure",
        "Database Failure",
        "Application Failure"
    }

    assert 0 <= result["confidence"] <= 100


# TEST 6: Classification probabilities

def test_classification_probabilities():

    result = predict_incident(
        "Application database connection failed."
    )

    probabilities = result["class_probabilities"]

    assert len(probabilities) == 7

    assert sum(probabilities.values()) == pytest.approx(
        100, abs=0.1
    )


# TEST 7: Reject empty log

def test_empty_log():

    with pytest.raises(ValueError):
        predict_incident("")


# TEST 8: Reject invalid log type

def test_invalid_log():

    with pytest.raises(ValueError):
        predict_incident(12345)


# TEST 9: Normal anomaly prediction

def test_normal_anomaly_prediction(normal_metrics):

    result = detect_anomaly(normal_metrics)

    assert isinstance(result["is_anomaly"], bool)

    assert isinstance(
        result["anomaly_score"], (int, float)
    )


# TEST 10: Extreme anomaly detection

def test_extreme_anomaly(abnormal_metrics):

    result = detect_anomaly(abnormal_metrics)

    assert result["is_anomaly"] is True

    assert result["requires_investigation"] is True


# TEST 11: Missing anomaly metrics

def test_missing_anomaly_metrics(normal_metrics):

    del normal_metrics["cpu_usage"]

    with pytest.raises(ValueError):
        detect_anomaly(normal_metrics)


# TEST 12: Invalid anomaly metrics

def test_invalid_anomaly_metrics(normal_metrics):

    normal_metrics["cpu_usage"] = "invalid"

    with pytest.raises(ValueError):
        detect_anomaly(normal_metrics)


# TEST 13: Normal severity prediction

def test_normal_severity(normal_metrics):

    result = predict_severity(normal_metrics)

    assert result["severity"] in {
        "Low", "Medium", "High", "Critical"
    }

    assert 0 <= result["confidence"] <= 100


# TEST 14: Extreme severity prediction

def test_extreme_severity(abnormal_metrics):

    result = predict_severity(abnormal_metrics)

    assert result["severity"] in {
        "High", "Critical"
    }

    assert result["requires_human_review"] is True


# TEST 15: Severity probabilities

def test_severity_probabilities(normal_metrics):

    result = predict_severity(normal_metrics)

    probabilities = result["class_probabilities"]

    assert sum(probabilities.values()) == pytest.approx(
        100, abs=0.1
    )


# TEST 16: Missing severity metrics

def test_missing_severity_metrics(normal_metrics):

    del normal_metrics["memory_usage"]

    with pytest.raises(ValueError):
        predict_severity(normal_metrics)


# TEST 17: Future failure prediction

def test_failure_prediction(metrics_history):

    result = predict_failure(metrics_history)

    assert 0 <= result["failure_risk"] <= 100

    assert result["risk_level"] in {
        "Low", "Medium", "High", "Critical"
    }

    assert result["prediction_horizon_minutes"] == 15

    assert result["observations_analyzed"] == 10


# TEST 18: Insufficient metrics history

def test_insufficient_history(metrics_history):

    with pytest.raises(ValueError):
        predict_failure(metrics_history[:5])


# TEST 19: Missing historical metrics

def test_missing_historical_metrics(metrics_history):

    for record in metrics_history:
        del record["cpu_usage"]

    with pytest.raises(ValueError):
        predict_failure(metrics_history)


# TEST 20: Failure prediction safety

def test_failure_prediction_safety(metrics_history):

    result = predict_failure(metrics_history)

    assert result["requires_human_review"] is True

    assert isinstance(result["early_warning"], bool)