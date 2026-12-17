
import uuid

from flask import Blueprint, jsonify, request, g, current_app

from backend.models import Incident, Prediction


predictions_bp = Blueprint(
    "predictions",
    __name__,
    url_prefix="/api/incidents"
)


# Convert prediction record into JSON
def prediction_to_dict(prediction):
    return {
        "id": str(prediction.id),
        "incident_id": str(prediction.incident_id),
        "predicted_category": prediction.predicted_category,
        "predicted_severity": prediction.predicted_severity,
        "confidence": (
            float(prediction.confidence)
            if prediction.confidence is not None else None
        ),
        "model_name": prediction.model_name,
        "prediction_details": prediction.prediction_details,
        "created_at": (
            prediction.created_at.isoformat()
            if prediction.created_at else None
        )
    }


# Validate UUID
def parse_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None


# CREATE PREDICTION
@predictions_bp.route("/<incident_id>/predictions", methods=["POST"])
def create_prediction(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required"}), 400

    session = g.db_session

    try:
        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        confidence = data.get("confidence")

        if confidence is not None:
            try:
                confidence = float(confidence)
            except (ValueError, TypeError):
                return jsonify({"error": "Confidence must be a number"}), 400

            if not 0 <= confidence <= 1:
                return jsonify({
                    "error": "Confidence must be between 0 and 1"
                }), 400

        prediction = Prediction(
            incident_id=incident_uuid,
            predicted_category=data.get("predicted_category"),
            predicted_severity=data.get("predicted_severity"),
            confidence=confidence,
            model_name=data.get("model_name"),
            prediction_details=data.get("prediction_details")
        )

        session.add(prediction)
        session.commit()
        session.refresh(prediction)

        return jsonify({
            "message": "Prediction created successfully",
            "prediction": prediction_to_dict(prediction)
        }), 201

    except Exception:
        session.rollback()
        current_app.logger.exception("Creating prediction failed")

        return jsonify({
            "error": "Failed to create prediction"
        }), 500


# GET ALL PREDICTIONS FOR ONE INCIDENT
@predictions_bp.route("/<incident_id>/predictions", methods=["GET"])
def get_incident_predictions(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({"error": "Invalid incident ID"}), 400

    try:
        session = g.db_session

        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({"error": "Incident not found"}), 404

        predictions = (
            session.query(Prediction)
            .filter(Prediction.incident_id == incident_uuid)
            .order_by(Prediction.created_at.desc())
            .all()
        )

        return jsonify({
            "incident_id": str(incident_uuid),
            "total_predictions": len(predictions),
            "predictions": [
                prediction_to_dict(prediction)
                for prediction in predictions
            ]
        }), 200

    except Exception:
        current_app.logger.exception("Fetching predictions failed")

        return jsonify({
            "error": "Failed to retrieve predictions"
        }), 500
