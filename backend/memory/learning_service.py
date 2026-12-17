import hashlib
import json
import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.database import SessionLocal, engine
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from backend.models import LearningRecord
from backend.memory.feedback import submit_feedback


class LearningConflict(Exception):
    pass


class LearningInProgress(Exception):
    pass


class LearningUnavailable(Exception):
    pass


def reconcile_learning(resolution_id, external_write_status):
    """Reconcile interrupted learning only with an explicit write outcome."""
    if external_write_status not in {"stored", "not_stored"}:
        raise ValueError("External write status must be stored or not_stored")
    resolution_uuid = uuid.UUID(str(resolution_id))
    with SessionLocal.begin() as session:
        record = session.execute(
            select(LearningRecord)
            .where(LearningRecord.resolution_id == resolution_uuid)
            .with_for_update()
        ).scalar_one_or_none()
        if record is None:
            raise LearningUnavailable("Learning record not found")
        if external_write_status == "stored":
            record.status = "completed"
            return {"status": "completed", "retry_allowed": False}
        if record.status == "failed":
            record.status = "pending"
            return {"status": "pending", "retry_allowed": True}
        return {"status": record.status, "retry_allowed": False}


def generate_payload_hash(payload):

    serialized = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def process_learning(
    incident_id,
    resolution_id,
    error_log,
    root_cause,
    attempted_solution,
    successful,
    engineer_notes=""
):

    if not isinstance(successful, bool):
        raise ValueError(
            "Successful must be true or false"
        )

    resolution_uuid = uuid.UUID(str(resolution_id))
    incident_uuid = uuid.UUID(str(incident_id))

    document_id = (
        f"{incident_uuid}-{resolution_uuid}"
    )

    payload = {
        "incident_id": str(incident_uuid),
        "resolution_id": str(resolution_uuid),
        "error_log": error_log,
        "root_cause": root_cause,
        "attempted_solution": attempted_solution,
        "successful": successful,
        "engineer_notes": engineer_notes,
        "synthetic": True
    }

    payload_hash = generate_payload_hash(payload)

    # PHASE 1: Reserve the learning operation.

    with SessionLocal.begin() as session:

        statement = (
            (sqlite_insert if engine.dialect.name == "sqlite" else insert)(LearningRecord)
            .values(
                resolution_id=resolution_uuid,
                document_id=document_id,
                successful=successful,
                status="pending",
                payload_hash=payload_hash
            )
            .on_conflict_do_nothing(
                index_elements=["resolution_id"]
            )
        )

        session.execute(statement)

        record = session.execute(
            select(LearningRecord)
            .where(
                LearningRecord.resolution_id
                == resolution_uuid
            )
            .with_for_update()
        ).scalar_one()

        if record.payload_hash != payload_hash:

            raise LearningConflict(
                "Conflicting feedback already exists "
                "for this resolution."
            )

        if record.status == "completed":

            return {
                "learning_status": "success",
                "duplicate": True,
                "feedback": record.feedback_result
            }

        if record.status == "processing":

            raise LearningInProgress(
                "Learning is already in progress "
                "or requires reconciliation."
            )

        if record.status == "failed":

            raise LearningUnavailable(
                "Previous learning attempt failed. "
                "Reconciliation is required before retrying."
            )

        record.status = "processing"

        record_id = record.id

    # PHASE 2: Contact Hindsight.
    # No database transaction remains open here.

    try:

        feedback = submit_feedback(
            incident_id=str(incident_uuid),
            error_log=error_log,
            root_cause=root_cause,
            attempted_solution=attempted_solution,
            successful=successful,
            engineer_notes=engineer_notes,
            verified=True,
            feedback_id=str(resolution_uuid),
            synthetic=True
        )

        if feedback.get("memory_stored") is not True:

            raise RuntimeError(
                "Memory storage was not confirmed."
            )

    except Exception as error:

        with SessionLocal.begin() as session:

            record = session.get(
                LearningRecord,
                record_id,
                with_for_update=True
            )

            if record is not None:
                record.status = "failed"

        raise LearningUnavailable(
            "Learning failed. "
            "Check the memory service before retrying."
        ) from error

    # PHASE 3: Save the completed learning result.

    with SessionLocal.begin() as session:

        record = session.get(
            LearningRecord,
            record_id,
            with_for_update=True
        )

        if record is None:

            raise LearningUnavailable(
                "Learning record no longer exists."
            )

        record.status = "completed"
        record.feedback_result = feedback

    return {
        "learning_status": "success",
        "duplicate": False,
        "feedback": feedback
    }
