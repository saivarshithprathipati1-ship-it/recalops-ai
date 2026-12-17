import os
import uuid
import hmac

from flask import (
    Blueprint,
    jsonify,
    request,
    g,
    current_app
)

from backend.models import Incident, Resolution

from backend.memory.learning_service import (
    process_learning,
    LearningConflict,
    LearningInProgress,
    LearningUnavailable
)


resolutions_bp = Blueprint(
    "resolutions",
    __name__,
    url_prefix="/api/incidents"
)


def resolution_to_dict(resolution):

    return {
        "id": str(resolution.id),
        "incident_id": str(resolution.incident_id),
        "root_cause": resolution.root_cause,
        "resolution_steps": resolution.resolution_steps,
        "verified": resolution.verified,
        "verified_by": (
            str(resolution.verified_by)
            if resolution.verified_by else None
        ),
        "created_at": (
            resolution.created_at.isoformat()
            if resolution.created_at else None
        )
    }


def parse_uuid(value):

    try:
        return uuid.UUID(str(value))

    except (ValueError, TypeError, AttributeError):
        return None


def authorized_verifier():

    expected_token = os.getenv(
        "FEEDBACK_VERIFICATION_TOKEN", ""
    )

    provided_token = request.headers.get(
        "X-Verification-Token", ""
    )

    if not expected_token or not provided_token:
        return False

    return hmac.compare_digest(
        expected_token.encode("utf-8"),
        provided_token.encode("utf-8")
    )


# CREATE RESOLUTION

@resolutions_bp.route(
    "/<incident_id>/resolutions",
    methods=["POST"]
)
def create_resolution(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({
            "error": "Invalid incident ID"
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON object is required"
        }), 400

    resolution_steps = data.get("resolution_steps")
    root_cause = data.get("root_cause")

    if (
        not isinstance(resolution_steps, str)
        or not resolution_steps.strip()
        or len(resolution_steps) > 20000
    ):
        return jsonify({
            "error": "Valid resolution steps are required"
        }), 400

    if root_cause is not None and (
        not isinstance(root_cause, str)
        or len(root_cause) > 20000
    ):
        return jsonify({
            "error": "Invalid root cause"
        }), 400

    verified = data.get("verified", False)

    if not isinstance(verified, bool):
        return jsonify({
            "error": "Verified must be true or false"
        }), 400

    if verified and not authorized_verifier():
        return jsonify({
            "error": "Authorized verification required"
        }), 403

    if data.get("verified_by") is not None:
        return jsonify({
            "error": "Verifier identity requires authentication"
        }), 400

    session = g.db_session

    try:

        incident = session.get(
            Incident, incident_uuid
        )

        if incident is None:
            return jsonify({
                "error": "Incident not found"
            }), 404

        resolution = Resolution(
            incident_id=incident_uuid,
            root_cause=root_cause,
            resolution_steps=resolution_steps.strip(),
            verified=verified,
            verified_by=None
        )

        session.add(resolution)
        session.commit()
        session.refresh(resolution)

        return jsonify({
            "message": "Resolution created successfully",
            "resolution": resolution_to_dict(resolution)
        }), 201

    except Exception:

        session.rollback()

        current_app.logger.exception(
            "Creating resolution failed"
        )

        return jsonify({
            "error": "Failed to create resolution"
        }), 500


# GET ALL RESOLUTIONS

@resolutions_bp.route(
    "/<incident_id>/resolutions",
    methods=["GET"]
)
def get_incident_resolutions(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({
            "error": "Invalid incident ID"
        }), 400

    session = g.db_session

    try:

        incident = session.get(
            Incident, incident_uuid
        )

        if incident is None:
            return jsonify({
                "error": "Incident not found"
            }), 404

        resolutions = (
            session.query(Resolution)
            .filter(
                Resolution.incident_id == incident_uuid
            )
            .order_by(Resolution.created_at.desc())
            .all()
        )

        return jsonify({
            "incident_id": str(incident_uuid),
            "total_resolutions": len(resolutions),
            "resolutions": [
                resolution_to_dict(resolution)
                for resolution in resolutions
            ]
        }), 200

    except Exception:

        session.rollback()

        current_app.logger.exception(
            "Fetching resolutions failed"
        )

        return jsonify({
            "error": "Failed to retrieve resolutions"
        }), 500


# VERIFIED CONTINUOUS LEARNING

@resolutions_bp.route(
    "/<incident_id>/resolutions/<resolution_id>/learn",
    methods=["POST"]
)
def learn_from_resolution(
    incident_id,
    resolution_id
):

    if not authorized_verifier():
        return jsonify({
            "error": "Authorized verification required"
        }), 403

    incident_uuid = parse_uuid(incident_id)
    resolution_uuid = parse_uuid(resolution_id)

    if incident_uuid is None or resolution_uuid is None:
        return jsonify({
            "error": "Invalid incident or resolution ID"
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON object is required"
        }), 400

    successful = data.get("successful")
    engineer_notes = data.get("engineer_notes", "")
    synthetic = data.get("synthetic", True)

    if not isinstance(successful, bool):
        return jsonify({
            "error": "Successful must be true or false"
        }), 400

    if not isinstance(synthetic, bool):
        return jsonify({
            "error": "Synthetic must be true or false"
        }), 400

    if synthetic is not True:
        return jsonify({
            "error": "Only synthetic feedback is currently supported"
        }), 400

    if (
        not isinstance(engineer_notes, str)
        or len(engineer_notes) > 20000
    ):
        return jsonify({
            "error": "Invalid engineer notes"
        }), 400

    session = g.db_session

    try:

        incident = session.get(
            Incident, incident_uuid
        )

        if incident is None:
            return jsonify({
                "error": "Incident not found"
            }), 404

        resolution = session.get(
            Resolution, resolution_uuid
        )

        if (
            resolution is None
            or resolution.incident_id != incident_uuid
        ):
            return jsonify({
                "error": "Resolution not found"
            }), 404

        if not resolution.verified:
            return jsonify({
                "error": "Resolution must be verified before learning"
            }), 409

        error_log = (
            incident.description
            or incident.title
            or "Incident details unavailable"
        )

        root_cause = resolution.root_cause or ""

        attempted_solution = resolution.resolution_steps

        # Release the lookup transaction.
        session.rollback()

    except Exception:

        session.rollback()

        current_app.logger.exception(
            "Resolution lookup failed"
        )

        return jsonify({
            "error": "Failed to retrieve resolution"
        }), 500

    try:

        result = process_learning(
            incident_id=str(incident_uuid),
            resolution_id=str(resolution_uuid),
            error_log=error_log,
            root_cause=root_cause,
            attempted_solution=attempted_solution,
            successful=successful,
            engineer_notes=engineer_notes
        )

        duplicate = result["duplicate"]

        message = (
            "Feedback already learned. Returning stored result."
            if duplicate
            else "RecallOPS AI learned from verified feedback"
        )

        return jsonify({
            "message": message,
            "incident_id": str(incident_uuid),
            "resolution_id": str(resolution_uuid),
            "learning_status": result["learning_status"],
            "duplicate": duplicate,
            "feedback": result["feedback"]
        }), 200

    except LearningConflict:

        return jsonify({
            "error": "Conflicting feedback already exists",
            "learning_status": "conflict",
            "retry_allowed": False
        }), 409

    except LearningInProgress:

        return jsonify({
            "message": "Learning is already processing or requires reconciliation",
            "learning_status": "processing",
            "retry_allowed": False
        }), 409

    except LearningUnavailable:

        return jsonify({
            "message": "Learning requires reconciliation",
            "learning_status": "failed",
            "retry_allowed": False
        }), 503

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        current_app.logger.exception(
            "Learning operation failed"
        )

        return jsonify({
            "message": "Learning service unavailable",
            "learning_status": "failed",
            "retry_allowed": False
        }), 503