import json
import os
from datetime import datetime, timezone
from uuid import uuid4

from backend.memory.hindsight_client import retain_incident
from backend.ml.predict import redact_text


def validate_text(value, field_name, required=True):

    if value is None and not required:
        return ""

    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string.")

    value = value.strip()

    if required and not value:
        raise ValueError(f"{field_name} is required.")

    if len(value) > 20000:
        raise ValueError(f"{field_name} is too long.")

    return redact_text(value)


def submit_feedback(
    incident_id,
    error_log,
    root_cause,
    attempted_solution,
    successful,
    engineer_notes="",
    verified=False,
    feedback_id=None,
    synthetic=False
):

    incident_id = validate_text(
        incident_id, "Incident ID"
    )

    error_log = validate_text(
        error_log, "Error log"
    )

    root_cause = validate_text(
        root_cause, "Root cause", required=False
    )

    attempted_solution = validate_text(
        attempted_solution, "Attempted solution"
    )

    engineer_notes = validate_text(
        engineer_notes, "Engineer notes", required=False
    )

    if not isinstance(successful, bool):
        raise ValueError(
            "Successful must be True or False."
        )

    if not isinstance(synthetic, bool):
        raise ValueError(
            "Synthetic must be True or False."
        )

    if verified is not True:
        raise ValueError(
            "Engineer verification is required before learning."
        )

    if feedback_id is None:
        feedback_id = str(uuid4())
    else:
        feedback_id = validate_text(
            feedback_id, "Feedback ID"
        )

    status = "SUCCESSFUL" if successful else "FAILED"

    timestamp = datetime.now(timezone.utc).isoformat()

    document_id = f"{incident_id}-{feedback_id}"

    data_source = (
        "Synthetic demonstration"
        if synthetic
        else "Engineer reported incident"
    )

    memory_content = f"""
Verified Incident Feedback

Incident ID: {incident_id}
Feedback ID: {feedback_id}
Data Source: {data_source}

Error Logs:
{error_log}

Engineer Reported Root Cause:
{root_cause}

Attempted Solution:
{attempted_solution}

Resolution Status:
{status}

Engineer Notes:
{engineer_notes}

Human Verified: Yes
"""

    if successful:

        memory_content += """
Lesson:
This solution successfully resolved the reported incident.
Consider it for similar incidents after human review.
"""

    else:

        memory_content += """
Lesson:
This attempted solution did not resolve the incident.
Do not treat it as a proven successful solution.
Investigate alternative causes and solutions.
"""

    if synthetic:

        memory_content += """
Important:
This is synthetic demonstration feedback.
It is not evidence of a real production incident.
"""

    stored = retain_incident(
        incident_id=document_id,
        content=memory_content
    )

    if stored is not True:
        raise RuntimeError(
            "Hindsight memory storage was not confirmed."
        )

    return {
        "feedback_id": feedback_id,
        "incident_id": incident_id,
        "document_id": document_id,
        "status": status,
        "verified": True,
        "synthetic": synthetic,
        "memory_stored": True,
        "timestamp": timestamp,
        "memory_provider": "local_demo" if os.getenv("RECALLOPS_MODE", "demo") == "demo" else "hindsight",
        "message": "Verified feedback stored in local demo memory." if os.getenv("RECALLOPS_MODE", "demo") == "demo" else "Verified feedback stored in Hindsight."
    }


if __name__ == "__main__":

    result = submit_feedback(

        incident_id="DEMO-INC-003",

        error_log=(
            "Synthetic test: PostgreSQL connection pool "
            "exhaustion caused database timeouts."
        ),

        root_cause=(
            "Unreleased database connections."
        ),

        attempted_solution=(
            "Used context managers to ensure database "
            "connections were released after each request."
        ),

        successful=True,

        engineer_notes=(
            "Synthetic demonstration feedback only."
        ),

        verified=True,

        feedback_id="demo-feedback-003",

        synthetic=True
    )

    print(json.dumps(result, indent=4))