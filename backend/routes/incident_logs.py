
import uuid

from flask import Blueprint, jsonify, request, g, current_app

from backend.models import Incident, IncidentLog
from backend.ml.predict import redact_text


incident_logs_bp = Blueprint(
    "incident_logs",
    __name__,
    url_prefix="/api/incidents"
)


# Convert log record into JSON
def log_to_dict(log):
    return {
        "id": str(log.id),
        "incident_id": str(log.incident_id),
        "log_message": log.log_message,
        "log_level": log.log_level,
        "source": log.source,
        "created_at": (
            log.created_at.isoformat()
            if log.created_at else None
        )
    }


# Validate UUID
def parse_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None


# CREATE INCIDENT LOG
@incident_logs_bp.route("/<incident_id>/logs", methods=["POST"])
def create_incident_log(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required"}), 400

    log_message = data.get("log_message")

    if not isinstance(log_message, str) or not log_message.strip() or len(log_message) > 20000:
        return jsonify({"error": "Log message is required"}), 400

    level = data.get("log_level", "INFO")
    source = data.get("source")
    if not isinstance(level, str) or level.upper() not in {"DEBUG","INFO","WARNING","WARN","ERROR","CRITICAL","FATAL"}:
        return jsonify({"error": "Invalid log level"}), 400
    if source is not None and (not isinstance(source, str) or len(source) > 100):
        return jsonify({"error": "Invalid log source"}), 400
    session = g.db_session

    try:
        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        log = IncidentLog(
            incident_id=incident_uuid,
            log_message=redact_text(log_message.strip()),
            log_level=level.upper(),
            source=redact_text(source) if source is not None else None
        )

        session.add(log)
        session.commit()
        session.refresh(log)

        return jsonify({
            "message": "Incident log created successfully",
            "log": log_to_dict(log)
        }), 201

    except Exception:
        session.rollback()
        current_app.logger.exception("Creating incident log failed")

        return jsonify({
            "error": "Failed to create incident log"
        }), 500


# GET ALL LOGS FOR ONE INCIDENT
@incident_logs_bp.route("/<incident_id>/logs", methods=["GET"])
def get_incident_logs(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    try:
        session = g.db_session

        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        logs = (
            session.query(IncidentLog)
            .filter(IncidentLog.incident_id == incident_uuid)
            .order_by(IncidentLog.created_at.desc())
            .all()
        )

        return jsonify({
            "incident_id": str(incident_uuid),
            "total_logs": len(logs),
            "logs": [
                log_to_dict(log)
                for log in logs
            ]
        }), 200

    except Exception:
        current_app.logger.exception("Fetching incident logs failed")

        return jsonify({
            "error": "Failed to retrieve incident logs"
        }), 500
