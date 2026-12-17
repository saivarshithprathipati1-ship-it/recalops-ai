import pytest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone

from backend.ml.predict import (
    analyze_system,
    validate_metrics,
    validate_history,
    redact_text,
    safe_execute
)


@pytest.fixture
def sample_metrics():
    return {
        "cpu_usage": 75,
        "memory_usage": 80,
        "disk_usage": 65,
        "network_latency": 120,
        "error_rate": 5,
        "response_time": 1500,
        "active_connections": 250,
        "request_count": 1000
    }


@pytest.fixture
def sample_history(sample_metrics):

    start = datetime.now(timezone.utc)

    return [
        {
            **sample_metrics,
            "timestamp": (
                start + timedelta(minutes=i)
            ).isoformat()
        }
        for i in range(10)
    ]


# TEST 1: Valid metrics
def test_valid_metrics(sample_metrics):

    result = validate_metrics(sample_metrics)

    assert len(result) == 8
    assert result["cpu_usage"] == 75


# TEST 2: Missing metrics
def test_missing_metrics(sample_metrics):

    del sample_metrics["cpu_usage"]

    with pytest.raises(ValueError):
        validate_metrics(sample_metrics)


# TEST 3: Negative metrics
def test_negative_metrics(sample_metrics):

    sample_metrics["memory_usage"] = -10

    with pytest.raises(ValueError):
        validate_metrics(sample_metrics)


# TEST 4: Invalid percentage
def test_invalid_percentage(sample_metrics):

    sample_metrics["cpu_usage"] = 150

    with pytest.raises(ValueError):
        validate_metrics(sample_metrics)


# TEST 5: Invalid numeric value
def test_invalid_numeric_value(sample_metrics):

    sample_metrics["cpu_usage"] = "invalid"

    with pytest.raises(ValueError):
        validate_metrics(sample_metrics)


# TEST 6: Boolean metric rejection
def test_boolean_metric(sample_metrics):

    sample_metrics["cpu_usage"] = True

    with pytest.raises(ValueError):
        validate_metrics(sample_metrics)


# TEST 7: Infinite metric rejection
def test_infinite_metric(sample_metrics):

    sample_metrics["cpu_usage"] = float("inf")

    with pytest.raises(ValueError):
        validate_metrics(sample_metrics)


# TEST 8: NaN rejection
def test_nan_metric(sample_metrics):

    sample_metrics["cpu_usage"] = float("nan")

    with pytest.raises(ValueError):
        validate_metrics(sample_metrics)


# TEST 9: Valid metrics history
def test_valid_history(sample_history):

    result = validate_history(sample_history)

    assert len(result) == 10


# TEST 10: Insufficient history
def test_insufficient_history(sample_history):

    with pytest.raises(ValueError):
        validate_history(sample_history[:5])


# TEST 11: Invalid timestamp
def test_invalid_timestamp(sample_history):

    sample_history[0]["timestamp"] = "invalid"

    with pytest.raises(ValueError):
        validate_history(sample_history)


# TEST 12: Nonconsecutive timestamps
def test_nonconsecutive_history(sample_history):

    sample_history[5]["timestamp"] = (
        datetime.now(timezone.utc)
        + timedelta(hours=2)
    ).isoformat()

    with pytest.raises(ValueError):
        validate_history(sample_history)


# TEST 13: Empty incident log
def test_empty_error_log():

    with pytest.raises(ValueError):
        analyze_system("")


# TEST 14: Invalid incident log
def test_invalid_error_log():

    with pytest.raises(ValueError):
        analyze_system(12345)


# TEST 15: Oversized incident log
def test_oversized_error_log():

    with pytest.raises(ValueError):
        analyze_system("A" * 20001)


# TEST 16: Invalid memory flag
def test_invalid_memory_flag():

    with pytest.raises(ValueError):
        analyze_system(
            "Database connection failed",
            use_memory="yes"
        )


# TEST 17: Secret redaction
def test_secret_redaction(monkeypatch):

    secret = "gsk_fake_testing_secret_12345"

    monkeypatch.setenv("GROQ_API_KEY", secret)

    result = redact_text(
        f"Application error: {secret}"
    )

    assert secret not in result


# TEST 18: Successful module execution
def test_safe_execution_success():

    def sample_function():
        return {"prediction": "Database Failure"}

    result = safe_execute(sample_function)

    assert result["status"] == "success"

    assert result["result"]["prediction"] == (
        "Database Failure"
    )


# TEST 19: Failed module execution
def test_safe_execution_failure():

    def failing_function():
        raise RuntimeError("Test failure")

    result = safe_execute(failing_function)

    assert result["status"] == "error"
    assert result["result"] is None


# TEST 20: Complete intelligence analysis
def test_complete_intelligence_analysis(
    sample_metrics,
    sample_history
):

    with (
        patch(
            "backend.ml.predict.predict_incident",
            return_value={
                "incident_type": "Database Failure",
                "confidence": 95.0
            }
        ),
        patch(
            "backend.ml.predict.detect_anomaly",
            return_value={
                "is_anomaly": True,
                "anomaly_score": 0.12
            }
        ),
        patch(
            "backend.ml.predict.predict_severity",
            return_value={
                "severity": "High",
                "confidence": 92.0
            }
        ),
        patch(
            "backend.ml.predict.predict_failure",
            return_value={
                "failure_risk": 85.0,
                "risk_level": "Critical",
                "early_warning": True,
                "prediction_horizon_minutes": 15
            }
        ),
        patch(
            "backend.ml.predict.retrieve_memory",
            return_value=[
                "Connection leak resolved using context managers."
            ]
        ),
        patch(
            "backend.ml.predict.generate_ai_analysis",
            return_value={
                "severity": "High",
                "probable_root_cause": "Connection leak",
                "memory_used": True
            }
        )
    ):

        result = analyze_system(
            error_log="Database connection pool exhausted",
            metrics=sample_metrics,
            metrics_history=sample_history,
            use_memory=True,
            ongoing_failure=False
        )

        assert result["status"] == "completed"
        assert result["memory_count"] == 1
        assert result["final_severity"] == "High"
        assert result["requires_human_review"] is True
        assert result["automatic_resolution"] is False

        assert all(
            status == "success"
            for status in result["module_status"].values()
        )


# TEST 21: Hindsight unavailable
def test_hindsight_unavailable():

    with (
        patch(
            "backend.ml.predict.predict_incident",
            return_value={
                "incident_type": "Database Failure",
                "confidence": 90.0
            }
        ),
        patch(
            "backend.ml.predict.retrieve_memory",
            side_effect=RuntimeError(
                "Hindsight unavailable"
            )
        ),
        patch(
            "backend.ml.predict.generate_ai_analysis",
            return_value={
                "severity": "High",
                "memory_used": False
            }
        )
    ):

        result = analyze_system(
            error_log="Database timeout",
            use_memory=True
        )

        assert result["status"] == "partial"
        assert result["memory_count"] == 0
        assert result["module_status"]["hindsight"] == "error"
        assert result["module_status"]["ai_engine"] == "success"


# TEST 22: Memory disabled
def test_memory_disabled():

    with (
        patch(
            "backend.ml.predict.predict_incident",
            return_value={
                "incident_type": "Database Failure",
                "confidence": 90.0
            }
        ),
        patch(
            "backend.ml.predict.retrieve_memory"
        ) as mock_memory,
        patch(
            "backend.ml.predict.generate_ai_analysis",
            return_value={
                "severity": "High",
                "memory_used": False
            }
        )
    ):

        result = analyze_system(
            error_log="Database timeout",
            use_memory=False
        )

        assert result["memory_count"] == 0

        mock_memory.assert_not_called()


# TEST 23: AI service unavailable
def test_ai_unavailable():

    with (
        patch(
            "backend.ml.predict.predict_incident",
            return_value={
                "incident_type": "Database Failure",
                "confidence": 90.0
            }
        ),
        patch(
            "backend.ml.predict.generate_ai_analysis",
            side_effect=RuntimeError(
                "Groq unavailable"
            )
        )
    ):

        result = analyze_system(
            error_log="Database timeout",
            use_memory=False
        )

        assert result["status"] == "partial"
        assert result["module_status"]["ai_engine"] == "error"

        assert result["module_status"][
            "incident_classifier"
        ] == "success"


# TEST 24: Prevent automatic resolution
def test_automatic_resolution_disabled():

    with (
        patch(
            "backend.ml.predict.predict_incident",
            return_value={
                "incident_type": "Database Failure",
                "confidence": 90.0
            }
        ),
        patch(
            "backend.ml.predict.generate_ai_analysis",
            return_value={
                "severity": "Critical"
            }
        )
    ):

        result = analyze_system(
            error_log="Critical database failure",
            use_memory=False
        )

        assert result["automatic_resolution"] is False
        assert result["requires_human_review"] is True