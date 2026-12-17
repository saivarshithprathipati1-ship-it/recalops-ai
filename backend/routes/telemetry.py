from flask import (
    Blueprint,
    jsonify,
    request,
    current_app
)
from hmac import compare_digest

from backend.telemetry.collector import (
    TelemetryCollector
)

from backend.telemetry.storage import (
    TelemetryStorage,
    DB_PATH
)
from backend.telemetry.alerts import AlertStore
from backend.ml.predict import validate_history, safe_execute
from backend.ml.anomaly_detection import detect_anomaly
from backend.ml.severity_predictor import predict_severity
from backend.ml.failure_predictor import predict_failure


telemetry_bp = Blueprint(
    "telemetry",
    __name__,
    url_prefix="/api/telemetry"
)


# Initialize storage

def get_storage():

    path = current_app.config.get(
        "TELEMETRY_DB_PATH",
        DB_PATH
    )

    return TelemetryStorage(path or DB_PATH)


def get_alert_store():
    path = current_app.config.get("TELEMETRY_DB_PATH") or DB_PATH
    return AlertStore(path)


def authorized_telemetry_request():
    expected = current_app.config.get("TELEMETRY_AUTH_TOKEN", "")
    if not expected:
        return True
    provided = request.headers.get("X-Telemetry-Token", "")
    return bool(provided) and compare_digest(provided, expected)


# 1. Collect and store live telemetry

@telemetry_bp.route(
    "/collect",
    methods=["POST"]
)
def collect_telemetry():

    if not authorized_telemetry_request():
        return jsonify({"error": "Telemetry authentication required"}), 401

    # Keep collection disabled unless explicitly enabled.

    if not current_app.config.get(
        "TELEMETRY_COLLECTION_ENABLED",
        False
    ):

        return jsonify({
            "error": "Manual collection is disabled"
        }), 403

    try:

        collector = TelemetryCollector(
            latency_target=current_app.config.get("TELEMETRY_LATENCY_TARGET"),
            request_metrics=current_app.extensions.get("request_metrics")
        )

        telemetry = collector.collect(
            interval=1.0
        )

        storage = get_storage()

        stored = storage.save(telemetry)

        storage.prune(
            keep=current_app.config.get("TELEMETRY_RETENTION_RECORDS", 10080)
        )

        return jsonify({
            "message": "Telemetry collected successfully",
            "stored": stored,
            "telemetry": telemetry
        }), 201 if stored else 200

    except Exception:

        current_app.logger.exception(
            "Telemetry collection failed"
        )

        return jsonify({
            "error": "Unable to collect telemetry"
        }), 500


# 2. Retrieve latest observation

@telemetry_bp.route(
    "/latest",
    methods=["GET"]
)
def get_latest_telemetry():

    if not authorized_telemetry_request():
        return jsonify({"error": "Telemetry authentication required"}), 401

    try:

        storage = get_storage()

        telemetry = storage.get_latest()

        if telemetry is None:

            return jsonify({
                "message": "No telemetry available",
                "telemetry": None
            }), 404

        return jsonify({
            "telemetry": telemetry
        }), 200

    except Exception:

        current_app.logger.exception(
            "Latest telemetry retrieval failed"
        )

        return jsonify({
            "error": "Unable to retrieve telemetry"
        }), 500


# 3. Retrieve historical telemetry

@telemetry_bp.route(
    "/history",
    methods=["GET"]
)
def get_telemetry_history():

    if not authorized_telemetry_request():
        return jsonify({"error": "Telemetry authentication required"}), 401

    try:

        limit = int(
            request.args.get("limit", "60")
        )

        if not 1 <= limit <= 1440:

            raise ValueError

    except ValueError:

        return jsonify({
            "error": "Limit must be between 1 and 1440"
        }), 400

    try:

        storage = get_storage()

        history = storage.get_history(limit)

        return jsonify({
            "total_records": len(history),
            "limit": limit,
            "history": history
        }), 200

    except Exception:

        current_app.logger.exception(
            "Telemetry history retrieval failed"
        )

        return jsonify({
            "error": "Unable to retrieve history"
        }), 500


# 4. Retrieve statistical summary

@telemetry_bp.route(
    "/summary",
    methods=["GET"]
)
def get_telemetry_summary():

    if not authorized_telemetry_request():
        return jsonify({"error": "Telemetry authentication required"}), 401

    try:

        storage = get_storage()

        summary = storage.get_summary()

        return jsonify({
            "data_source": "live_system",
            "summary": summary
        }), 200

    except Exception:

        current_app.logger.exception(
            "Telemetry summary retrieval failed"
        )

        return jsonify({
            "error": "Unable to retrieve summary"
        }), 500


@telemetry_bp.route("/alerts", methods=["GET"])
def get_alert_history():
    if not authorized_telemetry_request():
        return jsonify({"error": "Telemetry authentication required"}), 401
    try:
        limit = int(request.args.get("limit", "100"))
        return jsonify({"alerts": get_alert_store().history(limit)}), 200
    except (ValueError, TypeError):
        return jsonify({"error": "Limit must be between 1 and 1000"}), 400


@telemetry_bp.route("/alerts/<alert_id>/acknowledge", methods=["POST"])
def acknowledge_alert(alert_id):
    if not authorized_telemetry_request():
        return jsonify({"error": "Telemetry authentication required"}), 401
    alert = get_alert_store().acknowledge(alert_id)
    if alert is None:
        return jsonify({"error": "Alert not found or already acknowledged"}), 404
    return jsonify({"alert": alert}), 200


@telemetry_bp.route("/predict", methods=["POST"])
def predict_from_telemetry():
    """Run ML only when a complete, consecutive telemetry window is valid."""
    if not authorized_telemetry_request():
        return jsonify({"error": "Telemetry authentication required"}), 401
    body = request.get_json(silent=True)
    history = body.get("history") if isinstance(body, dict) else None
    try:
        validated = validate_history(history)
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error), "inference": "skipped"}), 400
    current = validated[-1]
    result = {
        "anomaly": safe_execute(detect_anomaly, current),
        "severity": safe_execute(predict_severity, current),
        "failure": safe_execute(predict_failure, validated),
        "data_source": "user_supplied_metrics",
        "human_review_required": True,
    }
    generated_alerts = []
    anomaly = result["anomaly"].get("result") if result["anomaly"]["status"] == "success" else None
    if anomaly and anomaly.get("is_anomaly"):
        generated_alerts.append({"type": "ANOMALY", "severity": "High", "message": "Abnormal telemetry behaviour detected."})
    failure = result["failure"].get("result") if result["failure"]["status"] == "success" else None
    if failure and failure.get("early_warning"):
        generated_alerts.append({"type": "FUTURE_FAILURE", "severity": failure.get("risk_level", "Medium"), "message": "Elevated estimated failure risk."})
    persisted = []
    alert_store = get_alert_store()
    for alert in generated_alerts:
        saved, _ = alert_store.create(alert)
        persisted.append(saved)
    result["alerts"] = persisted
    return jsonify(result), 200
