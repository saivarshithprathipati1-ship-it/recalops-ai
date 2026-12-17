
import uuid

from flask import Blueprint, jsonify, request, g, current_app

from backend.models import Incident, Resolution


resolutions_bp = Blueprint(
    "resolutions",
    __name__,
    url_prefix="/api/incidents"
)


# Convert resolution record into JSON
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


# Validate UUID
def parse_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None


# CREATE RESOLUTION
@resolutions_bp.route("/<incident_id>/resolutions", methods=["POST"])
def create_resolution(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required"}), 400

    resolution_steps = data.get("resolution_steps")

    if not isinstance(resolution_steps, str) or not resolution_steps.strip():
        return jsonify({"error": "Resolution steps are required"}), 400

    verified = data.get("verified", False)

    if not isinstance(verified, bool):
        return jsonify({"error": "Verified must be true or false"}), 400

    verified_by = data.get("verified_by")

    if verified_by is not None:
        verified_by = parse_uuid(verified_by)

        if verified_by is None:
            return jsonify({"error": "Invalid verified_by user ID"}), 400

    session = g.db_session

    try:
        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        resolution = Resolution(
            incident_id=incident_uuid,
            root_cause=data.get("root_cause"),
            resolution_steps=resolution_steps.strip(),
            verified=verified,
            verified_by=verified_by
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
        current_app.logger.exception("Creating resolution failed")

        return jsonify({
            "error": "Failed to create resolution"
        }), 500


# GET ALL RESOLUTIONS FOR ONE INCIDENT
@resolutions_bp.route("/<incident_id>/resolutions", methods=["GET"])
def get_incident_resolutions(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    try:
        session = g.db_session

        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        resolutions = (
            session.query(Resolution)
            .filter(Resolution.incident_id == incident_uuid)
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
        current_app.logger.exception("Fetching resolutions failed")

        return jsonify({
            "error": "Failed to retrieve resolutions"
        }), 500
