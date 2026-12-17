import pytest

from backend.agents.incident_agent import validate_analysis_response


def valid_response():
    return {
        "incident_title": "Database timeout",
        "category": "database",
        "severity": "high",
        "summary": "Connections timed out.",
        "probable_root_cause": "Pool exhaustion.",
        "alternative_causes": [],
        "diagnostic_steps": ["Inspect pool metrics"],
        "recommended_solutions": ["Review pool limits"],
        "preventive_measures": [],
        "memory_used": False,
        "requires_human_review": False,
    }


def test_validation_normalizes_severity_and_forces_review():
    result = validate_analysis_response(valid_response())
    assert result["severity"] == "High"
    assert result["requires_human_review"] is True


def test_validation_rejects_missing_fields():
    payload = valid_response()
    del payload["summary"]
    with pytest.raises(ValueError):
        validate_analysis_response(payload)


def test_validation_rejects_unapproved_severity():
    payload = valid_response()
    payload["severity"] = "Emergency"
    with pytest.raises(ValueError):
        validate_analysis_response(payload)
