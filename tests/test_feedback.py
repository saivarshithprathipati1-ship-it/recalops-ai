import pytest
from unittest.mock import patch

from backend.memory.feedback import submit_feedback


@pytest.fixture
def feedback_data():
    return {
        "incident_id": "TEST-INC-001",
        "error_log": "PostgreSQL connection pool exhausted.",
        "root_cause": "Unreleased database connections.",
        "attempted_solution": "Use context managers.",
        "successful": True,
        "engineer_notes": "Synthetic automated test.",
        "verified": True,
        "feedback_id": "test-feedback-001",
        "synthetic": True
    }


# TEST 1: Successful feedback
def test_successful_feedback(feedback_data):

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=True
    ) as mock_retain:

        result = submit_feedback(**feedback_data)

        assert result["status"] == "SUCCESSFUL"
        assert result["memory_stored"] is True
        assert result["verified"] is True

        mock_retain.assert_called_once()


# TEST 2: Failed solution feedback
def test_failed_feedback(feedback_data):

    feedback_data["successful"] = False

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=True
    ):

        result = submit_feedback(**feedback_data)

        assert result["status"] == "FAILED"
        assert result["memory_stored"] is True


# TEST 3: Reject unverified feedback
def test_unverified_feedback(feedback_data):

    feedback_data["verified"] = False

    with patch(
        "backend.memory.feedback.retain_incident"
    ) as mock_retain:

        with pytest.raises(ValueError):
            submit_feedback(**feedback_data)

        mock_retain.assert_not_called()


# TEST 4: Reject empty incident ID
def test_empty_incident_id(feedback_data):

    feedback_data["incident_id"] = ""

    with pytest.raises(ValueError):
        submit_feedback(**feedback_data)


# TEST 5: Reject empty solution
def test_empty_solution(feedback_data):

    feedback_data["attempted_solution"] = ""

    with pytest.raises(ValueError):
        submit_feedback(**feedback_data)


# TEST 6: Reject invalid success status
def test_invalid_success_status(feedback_data):

    feedback_data["successful"] = "yes"

    with pytest.raises(ValueError):
        submit_feedback(**feedback_data)


# TEST 7: Reject invalid synthetic flag
def test_invalid_synthetic_flag(feedback_data):

    feedback_data["synthetic"] = "yes"

    with pytest.raises(ValueError):
        submit_feedback(**feedback_data)


# TEST 8: Verify document ID
def test_document_id(feedback_data):

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=True
    ):

        result = submit_feedback(**feedback_data)

        assert result["document_id"] == (
            "TEST-INC-001-test-feedback-001"
        )


# TEST 9: Verify synthetic data flag
def test_synthetic_feedback(feedback_data):

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=True
    ):

        result = submit_feedback(**feedback_data)

        assert result["synthetic"] is True


# TEST 10: Handle Hindsight failure
def test_hindsight_failure(feedback_data):

    with patch(
        "backend.memory.feedback.retain_incident",
        side_effect=RuntimeError("Service unavailable")
    ):

        with pytest.raises(RuntimeError):
            submit_feedback(**feedback_data)


# TEST 11: Handle unsuccessful memory storage
def test_memory_storage_failure(feedback_data):

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=False
    ):

        with pytest.raises(RuntimeError):
            submit_feedback(**feedback_data)


# TEST 12: Verify secret redaction
def test_secret_redaction(feedback_data, monkeypatch):

    fake_secret = "gsk_test_secret_123456789"

    monkeypatch.setenv("GROQ_API_KEY", fake_secret)

    feedback_data["error_log"] = (
        f"Application error. API key: {fake_secret}"
    )

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=True
    ) as mock_retain:

        submit_feedback(**feedback_data)

        stored_content = mock_retain.call_args.kwargs["content"]

        assert fake_secret not in stored_content


# TEST 13: Verify failed experience content
def test_failed_experience_content(feedback_data):

    feedback_data["successful"] = False

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=True
    ) as mock_retain:

        submit_feedback(**feedback_data)

        content = mock_retain.call_args.kwargs["content"]

        assert "FAILED" in content
        assert feedback_data["attempted_solution"] in content


# TEST 14: Verify consistent document IDs
def test_consistent_document_id(feedback_data):

    with patch(
        "backend.memory.feedback.retain_incident",
        return_value=True
    ):

        first = submit_feedback(**feedback_data)
        second = submit_feedback(**feedback_data)

        assert first["document_id"] == second["document_id"]


# TEST 15: Reject oversized input
def test_oversized_input(feedback_data):

    feedback_data["error_log"] = "A" * 20001

    with pytest.raises(ValueError):
        submit_feedback(**feedback_data)