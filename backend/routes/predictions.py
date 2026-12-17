import uuid
import math

from flask import Blueprint, jsonify, request, g, current_app

from backend.models import Incident, Prediction
from backend.ml.predict import redact_text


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


# ==========================================
# CREATE PREDICTION
# ==========================================

@predictions_bp.route(
    "/<incident_id>/predictions",
    methods=["POST"]
)
def create_prediction(incident_id):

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

    session = g.db_session

    try:
        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({
                "error": "Incident not found"
            }), 404

        for key, max_len in (("predicted_category", 100), ("predicted_severity", 20), ("model_name", 100)):
            value = data.get(key)
            if value is not None:
                if not isinstance(value, str) or not value.strip() or len(value) > max_len:
                    return jsonify({"error": f"Invalid {key}"}), 400
                data[key] = redact_text(value.strip())
        details = data.get("prediction_details")
        if details is not None and not isinstance(details, dict):
            return jsonify({"error": "prediction_details must be an object"}), 400

        confidence = data.get("confidence")

        if confidence is not None:

            try:
                if isinstance(confidence, bool):
                    raise ValueError()

                confidence = float(confidence)

            except (ValueError, TypeError):
                return jsonify({
                    "error": "Confidence must be a number"
                }), 400

            if (
                not math.isfinite(confidence)
                or not 0 <= confidence <= 1
            ):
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

        current_app.logger.exception(
            "Creating prediction failed"
        )

        return jsonify({
            "error": "Failed to create prediction"
        }), 500


# ==========================================
# GET ALL PREDICTIONS FOR ONE INCIDENT
# ==========================================

@predictions_bp.route(
    "/<incident_id>/predictions",
    methods=["GET"]
)
def get_incident_predictions(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({
            "error": "Invalid incident ID"
        }), 400

    session = g.db_session

    try:

        incident = session.get(Incident, incident_uuid)

        if incident is None:
            return jsonify({
                "error": "Incident not found"
            }), 404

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

        session.rollback()

        current_app.logger.exception(
            "Fetching predictions failed"
        )

        return jsonify({
            "error": "Failed to retrieve predictions"
        }), 500


# ==========================================
# AI / ML INCIDENT ANALYSIS
# ==========================================

@predictions_bp.route(
    "/<incident_id>/analyze",
    methods=["POST"]
)
def analyze_incident(incident_id):

    incident_uuid = parse_uuid(incident_id)

    if incident_uuid is None:
        return jsonify({
            "error": "Invalid incident ID"
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "JSON request body required"
        }), 400

    error_log = data.get("error_log", "")

    if not isinstance(error_log, str) or not error_log.strip():
        return jsonify({
            "error": "error_log is required"
        }), 400

    if len(error_log) > 20000:
        return jsonify({
            "error": "error_log exceeds maximum length"
        }), 400

    metrics = data.get("metrics")
    metrics_history = data.get("metrics_history")
    use_memory = data.get("use_memory", True)
    ongoing_failure = data.get("ongoing_failure")

    # Validate memory configuration
    if not isinstance(use_memory, bool):
        return jsonify({
            "error": "use_memory must be a boolean"
        }), 400

    # Validate failure status
    if ongoing_failure is not None and not isinstance(
        ongoing_failure, bool
    ):
        return jsonify({
            "error": "ongoing_failure must be a boolean"
        }), 400

    # Validate current system metrics
    if metrics is not None and not isinstance(metrics, dict):
        return jsonify({
            "error": "metrics must be an object"
        }), 400

    # Validate historical system metrics
    if metrics_history is not None:

        if not isinstance(metrics_history, list):
            return jsonify({
                "error": "metrics_history must be a list"
            }), 400

        if not 10 <= len(metrics_history) <= 1440:
            return jsonify({
                "error": "metrics_history must contain 10 to 1440 observations"
            }), 400

    session = g.db_session

    try:

        # Check whether the incident exists
        incident = session.get(
            Incident,
            incident_uuid
        )

        if incident is None:
            return jsonify({
                "error": "Incident not found"
            }), 404

        # Release database connection before AI processing
        session.rollback()

        # Import unified AI/ML intelligence engine
        from backend.ml.predict import analyze_system

        try:

            report = analyze_system(
                error_log=error_log,
                metrics=metrics,
                metrics_history=metrics_history,
                use_memory=use_memory,
                ongoing_failure=ongoing_failure
            )

        except ValueError:
            return jsonify({
                "error": "Invalid analysis input"
            }), 400

        # Verify that at least one analytical module succeeded
        module_status = report.get("module_status", {})

        analytical_modules = [
            "incident_classifier",
            "anomaly_detector",
            "severity_predictor",
            "failure_predictor",
            "ai_engine"
        ]

        analysis_succeeded = any(
            module_status.get(module) == "success"
            for module in analytical_modules
        )

        if (
            report.get("status") == "failed"
            or not analysis_succeeded
        ):
            return jsonify({
                "error": "Analysis failed",
                "module_status": module_status
            }), 503

        # Extract ML analysis
        ml_analysis = report.get("ml_analysis", {})

        classification = (
            ml_analysis
            .get("classification", {})
            .get("result") or {}
        )

        # Extract Groq AI analysis
        ai_result = (
            report
            .get("ai_analysis", {})
            .get("result") or {}
        )

        # Determine incident category
        category = (
            classification.get("incident_type")
            or ai_result.get("category")
            or "Unknown"
        )

        # Determine final incident severity
        severity = report.get(
            "final_severity",
            "Unknown"
        )

        # Convert percentage confidence into database format
        confidence = classification.get("confidence")

        if confidence is not None:

            confidence = float(confidence) / 100

            if (
                not math.isfinite(confidence)
                or not 0 <= confidence <= 1
            ):
                confidence = None

        # Confirm that the incident still exists
        if session.get(Incident, incident_uuid) is None:
            return jsonify({
                "error": "Incident no longer exists"
            }), 404

        # Create database prediction record
        prediction = Prediction(
            incident_id=incident_uuid,
            predicted_category=str(category)[:100],
            predicted_severity=str(severity)[:20],
            confidence=confidence,
            model_name="RecallOPS AI Intelligence Engine",
            prediction_details=report
        )

        # Save prediction to PostgreSQL
        session.add(prediction)
        session.commit()
        session.refresh(prediction)

        # Return complete intelligence report
        return jsonify({
            "message": "Incident analysis saved",
            "analysis_status": report.get("status"),
            "incident_id": str(incident_uuid),
            "prediction": prediction_to_dict(prediction),
            "analysis": report
        }), 201

    except Exception:

        session.rollback()

        current_app.logger.exception(
            "Incident analysis failed"
        )

        return jsonify({
            "error": "Unable to analyze incident"
        }), 500