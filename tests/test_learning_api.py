import pytest

from uuid import uuid4
from unittest.mock import MagicMock, patch
from types import SimpleNamespace
from flask import Flask, g

from backend.routes.resolutions import resolutions_bp
from backend.models import Incident, Resolution

from backend.memory.learning_service import (
    LearningConflict,
    LearningInProgress,
    LearningUnavailable
)


@pytest.fixture
def setup_api(monkeypatch):

    monkeypatch.setenv(
        "FEEDBACK_VERIFICATION_TOKEN",
        "test-verification-token"
    )

    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(resolutions_bp)

    db = MagicMock()

    incident_id = uuid4()
    resolution_id = uuid4()

    incident = SimpleNamespace(
        id=incident_id,
        title="Database failure",
        description="Synthetic connection leak"
    )

    resolution = SimpleNamespace(
        id=resolution_id,
        incident_id=incident_id,
        verified=True,
        root_cause="Unreleased connections",
        resolution_steps="Use context managers"
    )

    def get_record(model, record_id):

        if model is Incident and record_id == incident_id:
            return incident

        if model is Resolution and record_id == resolution_id:
            return resolution

        return None

    db.get.side_effect = get_record

    @app.before_request
    def attach_database():
        g.db_session = db

    with patch(
        "backend.routes.resolutions.process_learning"
    ) as mock_learning:

        mock_learning.return_value = {
            "learning_status": "success",
            "duplicate": False,
            "feedback": {
                "status": "SUCCESSFUL",
                "memory_stored": True,
                "verified": True,
                "synthetic": True
            }
        }

        yield {
            "client": app.test_client(),
            "db": db,
            "incident": incident,
            "resolution": resolution,
            "incident_id": incident_id,
            "resolution_id": resolution_id,
            "mock_learning": mock_learning,
            "url": (
                f"/api/incidents/{incident_id}"
                f"/resolutions/{resolution_id}/learn"
            ),
            "headers": {
                "X-Verification-Token":
                    "test-verification-token"
            },
            "body": {
                "successful": True,
                "engineer_notes": "Synthetic test",
                "synthetic": True
            }
        }


def send_feedback(api, body=None):

    return api["client"].post(
        api["url"],
        json=api["body"] if body is None else body,
        headers=api["headers"]
    )


# TEST 1
def test_missing_token(setup_api):

    response = setup_api["client"].post(
        setup_api["url"],
        json=setup_api["body"]
    )

    assert response.status_code == 403
    setup_api["mock_learning"].assert_not_called()


# TEST 2
def test_invalid_token(setup_api):

    response = setup_api["client"].post(
        setup_api["url"],
        json=setup_api["body"],
        headers={
            "X-Verification-Token": "wrong-token"
        }
    )

    assert response.status_code == 403
    setup_api["mock_learning"].assert_not_called()


# TEST 3
def test_invalid_incident_id(setup_api):

    setup_api["url"] = (
        "/api/incidents/invalid-id/resolutions/"
        f"{setup_api['resolution_id']}/learn"
    )

    response = send_feedback(setup_api)

    assert response.status_code == 400


# TEST 4
def test_invalid_resolution_id(setup_api):

    setup_api["url"] = (
        f"/api/incidents/{setup_api['incident_id']}"
        "/resolutions/invalid-id/learn"
    )

    response = send_feedback(setup_api)

    assert response.status_code == 400


# TEST 5
def test_missing_successful_field(setup_api):

    body = setup_api["body"].copy()
    del body["successful"]

    response = send_feedback(setup_api, body)

    assert response.status_code == 400


# TEST 6
def test_invalid_successful_field(setup_api):

    body = setup_api["body"].copy()
    body["successful"] = "yes"

    response = send_feedback(setup_api, body)

    assert response.status_code == 400


# TEST 7
def test_invalid_synthetic_flag(setup_api):

    body = setup_api["body"].copy()
    body["synthetic"] = "yes"

    response = send_feedback(setup_api, body)

    assert response.status_code == 400


# TEST 8
def test_reject_production_feedback(setup_api):

    body = setup_api["body"].copy()
    body["synthetic"] = False

    response = send_feedback(setup_api, body)

    assert response.status_code == 400


# TEST 9
def test_unverified_resolution(setup_api):

    setup_api["resolution"].verified = False

    response = send_feedback(setup_api)

    assert response.status_code == 409

    setup_api["mock_learning"].assert_not_called()


# TEST 10
def test_successful_learning(setup_api):

    response = send_feedback(setup_api)

    assert response.status_code == 200

    result = response.get_json()

    assert result["learning_status"] == "success"
    assert result["duplicate"] is False
    assert result["feedback"]["memory_stored"] is True

    setup_api["mock_learning"].assert_called_once()


# TEST 11
def test_failed_solution_learning(setup_api):

    body = setup_api["body"].copy()
    body["successful"] = False

    setup_api["mock_learning"].return_value = {
        "learning_status": "success",
        "duplicate": False,
        "feedback": {
            "status": "FAILED",
            "memory_stored": True
        }
    }

    response = send_feedback(setup_api, body)

    assert response.status_code == 200

    result = response.get_json()

    assert result["feedback"]["status"] == "FAILED"

    assert (
        setup_api["mock_learning"]
        .call_args.kwargs["successful"] is False
    )


# TEST 12
def test_hindsight_service_failure(setup_api):

    setup_api["mock_learning"].side_effect = (
        LearningUnavailable("Memory unavailable")
    )

    response = send_feedback(setup_api)

    assert response.status_code == 503

    result = response.get_json()

    assert result["learning_status"] == "failed"
    assert result["retry_allowed"] is False


# TEST 13
def test_duplicate_feedback(setup_api):

    setup_api["mock_learning"].return_value = {
        "learning_status": "success",
        "duplicate": True,
        "feedback": {
            "status": "SUCCESSFUL",
            "memory_stored": True
        }
    }

    response = send_feedback(setup_api)

    assert response.status_code == 200

    result = response.get_json()

    assert result["duplicate"] is True
    assert result["learning_status"] == "success"


# TEST 14
def test_conflicting_feedback(setup_api):

    setup_api["mock_learning"].side_effect = (
        LearningConflict("Conflicting feedback")
    )

    response = send_feedback(setup_api)

    assert response.status_code == 409

    result = response.get_json()

    assert result["learning_status"] == "conflict"
    assert result["retry_allowed"] is False


# TEST 15
def test_learning_in_progress(setup_api):

    setup_api["mock_learning"].side_effect = (
        LearningInProgress("Already processing")
    )

    response = send_feedback(setup_api)

    assert response.status_code == 409

    result = response.get_json()

    assert result["learning_status"] == "processing"


# TEST 16
def test_incident_not_found(setup_api):

    setup_api["db"].get.side_effect = None
    setup_api["db"].get.return_value = None

    response = send_feedback(setup_api)

    assert response.status_code == 404

    setup_api["mock_learning"].assert_not_called()


# TEST 17
def test_resolution_not_found(setup_api):

    setup_api["db"].get.side_effect = [
        setup_api["incident"],
        None
    ]

    response = send_feedback(setup_api)

    assert response.status_code == 404

    setup_api["mock_learning"].assert_not_called()


# TEST 18
def test_resolution_incident_mismatch(setup_api):

    setup_api["resolution"].incident_id = uuid4()

    response = send_feedback(setup_api)

    assert response.status_code == 404

    setup_api["mock_learning"].assert_not_called()


# TEST 19
def test_invalid_engineer_notes(setup_api):

    body = setup_api["body"].copy()
    body["engineer_notes"] = 12345

    response = send_feedback(setup_api, body)

    assert response.status_code == 400


# TEST 20
def test_oversized_engineer_notes(setup_api):

    body = setup_api["body"].copy()
    body["engineer_notes"] = "A" * 20001

    response = send_feedback(setup_api, body)

    assert response.status_code == 400