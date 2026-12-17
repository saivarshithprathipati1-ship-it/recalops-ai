import pytest

from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from backend.memory.learning_service import (
    generate_payload_hash,
    process_learning,
    LearningConflict,
    LearningInProgress,
    LearningUnavailable
)


@pytest.fixture
def payload():

    return {
        "incident_id": str(uuid4()),
        "resolution_id": str(uuid4()),
        "error_log": "Synthetic database connection leak",
        "root_cause": "Unreleased connections",
        "attempted_solution": "Use context managers",
        "successful": True,
        "engineer_notes": "Synthetic automated test"
    }


@pytest.fixture
def setup_service(payload):

    hash_payload = {
        **payload,
        "synthetic": True
    }

    record = SimpleNamespace(
        id=uuid4(),
        resolution_id=payload["resolution_id"],
        payload_hash=generate_payload_hash(
            hash_payload
        ),
        status="pending",
        feedback_result=None
    )

    session = MagicMock()

    session.execute.return_value.scalar_one.return_value = (
        record
    )

    session.get.return_value = record

    with patch(
        "backend.memory.learning_service.SessionLocal"
    ) as mock_db:

        mock_db.begin.return_value.__enter__.return_value = (
            session
        )

        with patch(
            "backend.memory.learning_service.submit_feedback"
        ) as mock_feedback:

            mock_feedback.return_value = {
                "memory_stored": True,
                "status": "SUCCESSFUL",
                "verified": True,
                "synthetic": True
            }

            yield {
                "payload": payload,
                "record": record,
                "session": session,
                "mock_feedback": mock_feedback
            }


# TEST 1
def test_hash_consistency():

    data = {"successful": True, "notes": "Test"}

    assert (
        generate_payload_hash(data)
        == generate_payload_hash(data)
    )


# TEST 2
def test_hash_key_order():

    first = {"a": 1, "b": 2}
    second = {"b": 2, "a": 1}

    assert (
        generate_payload_hash(first)
        == generate_payload_hash(second)
    )


# TEST 3
def test_different_payload_hash():

    first = {"successful": True}
    second = {"successful": False}

    assert (
        generate_payload_hash(first)
        != generate_payload_hash(second)
    )


# TEST 4
def test_hash_length():

    result = generate_payload_hash(
        {"successful": True}
    )

    assert len(result) == 64


# TEST 5
def test_first_learning(setup_service):

    result = process_learning(
        **setup_service["payload"]
    )

    assert result["learning_status"] == "success"
    assert result["duplicate"] is False
    assert result["feedback"]["memory_stored"] is True

    assert setup_service["record"].status == "completed"

    setup_service["mock_feedback"].assert_called_once()


# TEST 6
def test_duplicate_learning(setup_service):

    first = process_learning(
        **setup_service["payload"]
    )

    second = process_learning(
        **setup_service["payload"]
    )

    assert first["duplicate"] is False
    assert second["duplicate"] is True

    assert first["feedback"] == second["feedback"]

    setup_service["mock_feedback"].assert_called_once()


# TEST 7
def test_conflicting_feedback(setup_service):

    process_learning(
        **setup_service["payload"]
    )

    changed_payload = setup_service["payload"].copy()
    changed_payload["successful"] = False

    with pytest.raises(LearningConflict):

        process_learning(**changed_payload)

    setup_service["mock_feedback"].assert_called_once()


# TEST 8
def test_learning_already_processing(setup_service):

    setup_service["record"].status = "processing"

    with pytest.raises(LearningInProgress):

        process_learning(
            **setup_service["payload"]
        )

    setup_service["mock_feedback"].assert_not_called()


# TEST 9
def test_previous_failure_blocked(setup_service):

    setup_service["record"].status = "failed"

    with pytest.raises(LearningUnavailable):

        process_learning(
            **setup_service["payload"]
        )

    setup_service["mock_feedback"].assert_not_called()


# TEST 10
def test_hindsight_failure(setup_service):

    setup_service["mock_feedback"].side_effect = (
        RuntimeError("Hindsight unavailable")
    )

    with pytest.raises(LearningUnavailable):

        process_learning(
            **setup_service["payload"]
        )

    assert setup_service["record"].status == "failed"


# TEST 11
def test_memory_storage_not_confirmed(setup_service):

    setup_service["mock_feedback"].return_value = {
        "memory_stored": False
    }

    with pytest.raises(LearningUnavailable):

        process_learning(
            **setup_service["payload"]
        )

    assert setup_service["record"].status == "failed"


# TEST 12
def test_invalid_successful_value(setup_service):

    changed_payload = setup_service["payload"].copy()
    changed_payload["successful"] = "yes"

    with pytest.raises(ValueError):

        process_learning(**changed_payload)

    setup_service["mock_feedback"].assert_not_called()


# TEST 13
def test_stable_feedback_identifier(setup_service):

    process_learning(
        **setup_service["payload"]
    )

    arguments = (
        setup_service["mock_feedback"]
        .call_args.kwargs
    )

    assert (
        arguments["feedback_id"]
        == setup_service["payload"]["resolution_id"]
    )


# TEST 14
def test_feedback_result_persisted(setup_service):

    result = process_learning(
        **setup_service["payload"]
    )

    assert (
        setup_service["record"].feedback_result
        == result["feedback"]
    )


# TEST 15
def test_failed_solution_learning(setup_service):

    changed_payload = setup_service["payload"].copy()
    changed_payload["successful"] = False

    setup_service["record"].payload_hash = (
        generate_payload_hash({
            **changed_payload,
            "synthetic": True
        })
    )

    setup_service["mock_feedback"].return_value = {
        "memory_stored": True,
        "status": "FAILED"
    }

    result = process_learning(**changed_payload)

    assert result["learning_status"] == "success"
    assert result["feedback"]["status"] == "FAILED"
    assert result["duplicate"] is False