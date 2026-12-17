import json
from datetime import datetime, timezone
from uuid import uuid4

from backend.memory.hindsight_client import retain_incident


def submit_feedback(
    incident_id,
    error_log,
    root_cause,
    attempted_solution,
    successful,
    engineer_notes="",
    verified=False
):

    if not incident_id.strip():
        raise ValueError("Incident ID is required.")

    if not attempted_solution.strip():
        raise ValueError("Solution is required.")

    if not isinstance(successful, bool):
        raise ValueError("Successful must be True or False.")

    if verified is not True:
        raise ValueError(
            "Engineer verification is required before learning."
        )

    feedback_id = str(uuid4())

    status = "SUCCESSFUL" if successful else "FAILED"

    timestamp = datetime.now(timezone.utc).isoformat()

    memory_content = f"""
    Verified Incident Feedback

    Incident ID: {incident_id}
    Feedback ID: {feedback_id}
    Timestamp: {timestamp}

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
        This solution successfully resolved this incident.
        Consider it for similar incidents after verification.
        """
    else:
        memory_content += """
        Lesson:
        This attempted solution did not resolve the incident.
        Avoid treating it as a proven successful solution.
        """

    retain_incident(
        incident_id=f"{incident_id}-{feedback_id}",
        content=memory_content
    )

    return {
        "feedback_id": feedback_id,
        "incident_id": incident_id,
        "status": status,
        "verified": True,
        "memory_stored": True,
        "timestamp": timestamp,
        "message": "Verified feedback stored in Hindsight."
    }


if __name__ == "__main__":

    result = submit_feedback(
        incident_id="DEMO-INC-002",

        error_log=(
            "Synthetic test: PostgreSQL connection timeout "
            "and connection pool exhausted."
        ),

        root_cause=(
            "Synthetic test: Unreleased database connections."
        ),

        attempted_solution=(
            "Corrected connection lifecycle management "
            "and closed unused database connections."
        ),

        successful=True,

        engineer_notes=(
            "Synthetic demonstration feedback only. "
            "Not a real production incident."
        ),

        verified=True
    )

    print(json.dumps(result, indent=4))