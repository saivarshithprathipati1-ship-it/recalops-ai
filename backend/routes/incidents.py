
import uuid

from flask import Blueprint, jsonify, request, g, current_app
from sqlalchemy.exc import IntegrityError

from backend.models import Incident
from backend.ml.predict import redact_text
from datetime import datetime, timezone


incidents_bp = Blueprint(
    "incidents",
    __name__,
    url_prefix="/api/incidents"
)


# Convert incident database record into JSON
def incident_to_dict(incident):
    return {
        "id": str(incident.id),
        "title": incident.title,
        "description": incident.description,
        "category": incident.category,
        "severity": incident.severity,
        "status": incident.status,
        "service_name": incident.service_name,
        "reported_by": (
            str(incident.reported_by)
            if incident.reported_by else None
        ),
        "created_at": (
            incident.created_at.isoformat()
            if incident.created_at else None
        ),
        "updated_at": (
            incident.updated_at.isoformat()
            if incident.updated_at else None
        )
    }


# Validate UUID
def parse_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None


def validate_incident_fields(data):
    limits = {"title": 255, "description": 20000, "category": 100, "service_name": 150}
    for field, limit in limits.items():
        if field not in data:
            continue
        value = data[field]
        if value is None and field in {"category", "service_name"}:
            continue
        if not isinstance(value, str) or len(value.strip()) > limit or (field in {"title", "description"} and not value.strip()):
            raise ValueError(f"Invalid {field}; maximum {limit} characters.")
        data[field] = redact_text(value.strip())
    for field, allowed in {"severity": {"low","medium","high","critical"}, "status":{"open","investigating","resolved","closed"}}.items():
        if field in data:
            value = data[field]
            if not isinstance(value, str) or value.lower() not in allowed:
                raise ValueError(f"Invalid {field}. Choose from {', '.join(sorted(allowed))}.")
            data[field] = value.lower()

# CREATE INCIDENT
@incidents_bp.route("/", methods=["POST"])
def create_incident():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required"}), 400

    try:
        validate_incident_fields(data)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    title = data.get("title")
    description = data.get("description")

    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "Incident title is required"}), 400

    if not isinstance(description, str) or not description.strip():
        return jsonify({"error": "Incident description is required"}), 400

    reported_by = data.get("reported_by")

    if reported_by is not None:
        reported_by = parse_uuid(reported_by)

        if reported_by is None:
            return jsonify({"error": "Invalid reported_by UUID"}), 400

    session = g.db_session

    try:
        incident = Incident(
            title=title.strip(),
            description=description.strip(),
            category=data.get("category"),
            severity=data.get("severity", "medium"),
            status=data.get("status", "open"),
            service_name=data.get("service_name"),
            reported_by=reported_by
        )

        session.add(incident)
        session.commit()
        session.refresh(incident)

        return jsonify({
            "message": "Incident created successfully",
            "incident": incident_to_dict(incident)
        }), 201

    except IntegrityError:
        session.rollback()

        return jsonify({
            "error": "Invalid user reference or database constraint"
        }), 400

    except Exception:
        session.rollback()
        current_app.logger.exception("Incident creation failed")

        return jsonify({
            "error": "Failed to create incident"
        }), 500


# GET ALL INCIDENTS
@incidents_bp.route("/", methods=["GET"])
def get_all_incidents():
    try:
        session = g.db_session

        incidents = (
            session.query(Incident)
            .order_by(Incident.created_at.desc())
            .all()
        )

        return jsonify({
            "total": len(incidents),
            "incidents": [
                incident_to_dict(incident)
                for incident in incidents
            ]
        }), 200

    except Exception:
        current_app.logger.exception("Fetching incidents failed")

        return jsonify({
            "error": "Failed to retrieve incidents"
        }), 500


# GET ONE INCIDENT
@incidents_bp.route("/<incident_id>", methods=["GET"])
def get_incident(incident_id):
    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    try:
        incident = g.db_session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        return jsonify({
            "incident": incident_to_dict(incident)
        }), 200

    except Exception:
        current_app.logger.exception("Fetching incident failed")

        return jsonify({
            "error": "Failed to retrieve incident"
        }), 500


# UPDATE INCIDENT
@incidents_bp.route("/<incident_id>", methods=["PUT"])
def update_incident(incident_id):
    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required"}), 400

    try:
        validate_incident_fields(data)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    allowed_fields = [
        "title",
        "description",
        "category",
        "severity",
        "status",
        "service_name",
        "reported_by"
    ]

    if not any(field in data for field in allowed_fields):
        return jsonify({"error": "No valid fields provided"}), 400

    session = g.db_session

    try:
        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        for field in allowed_fields:
            if field not in data:
                continue

            value = data[field]

            if field in ["title", "description"]:
                if not isinstance(value, str) or not value.strip():
                    return jsonify({
                        "error": f"{field} cannot be empty"
                    }), 400

                value = value.strip()

            if field == "reported_by" and value is not None:
                value = parse_uuid(value)

                if value is None:
                    return jsonify({
                        "error": "Invalid reported_by UUID"
                    }), 400

            setattr(incident, field, value)

        incident.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        session.commit()
        session.refresh(incident)

        return jsonify({
            "message": "Incident updated successfully",
            "incident": incident_to_dict(incident)
        }), 200

    except IntegrityError:
        session.rollback()

        return jsonify({
            "error": "Invalid user reference or database constraint"
        }), 400

    except Exception:
        session.rollback()
        current_app.logger.exception("Incident update failed")

        return jsonify({
            "error": "Failed to update incident"
        }), 500


# DELETE INCIDENT
@incidents_bp.route("/<incident_id>", methods=["DELETE"])
def delete_incident(incident_id):
    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    session = g.db_session

    try:
        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        session.delete(incident)
        session.commit()

        return jsonify({
            "message": "Incident deleted successfully"
        }), 200

    except Exception:
        session.rollback()
        current_app.logger.exception("Incident deletion failed")

        return jsonify({
            "error": "Failed to delete incident. It may have related records."
        }), 500
