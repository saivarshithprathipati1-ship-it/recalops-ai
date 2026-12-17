import json
import os
import re
import logging
import math

from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from backend.ml.preprocessing import NUMERIC_FEATURES
from backend.ml.incident_classifier import predict_incident
from backend.ml.anomaly_detection import detect_anomaly
from backend.ml.severity_predictor import predict_severity
from backend.ml.failure_predictor import predict_failure


logger = logging.getLogger(__name__)


SEVERITY_RANK = {
    "Low": 1,
    "Medium": 2,
    "High": 3,
    "Critical": 4
}


# ---------------------------------------------------
# 1. Sensitive information redaction
# ---------------------------------------------------

def redact_text(value):

    text = str(value)

    for name in [
        "GROQ_API_KEY",
        "HINDSIGHT_API_KEY",
        "PASSWORD",
        "DB_PASSWORD",
        "TELEMETRY_AUTH_TOKEN",
        "FEEDBACK_VERIFICATION_TOKEN",
        "DATABASE_URL",
        "SECRET_KEY"
    ]:

        secret = os.getenv(name)

        if secret and len(secret) >= 6:

            text = text.replace(
                secret,
                "[REDACTED]"
            )

    text = re.sub(
        r"\b(?:gsk_|hsk_|sb_secret_|sb_publishable_)[A-Za-z0-9_-]+",
        "[REDACTED_API_KEY]",
        text
    )

    text = re.sub(
        r"(?i)\bBearer\s+[A-Za-z0-9._~-]+",
        "Bearer [REDACTED]",
        text
    )

    text = re.sub(
        r"(?i)\b(password|api_key|token|secret)"
        r"\s*[:=]\s*[^\s,;]+",
        r"\1=[REDACTED]",
        text
    )

    return text


# ---------------------------------------------------
# 2. Validate numerical metrics
# ---------------------------------------------------

def validate_metrics(metrics):

    if not isinstance(metrics, dict):

        raise ValueError(
            "Metrics must be a dictionary."
        )

    clean_metrics = {}

    for feature in NUMERIC_FEATURES:

        if feature not in metrics:

            raise ValueError(
                f"Missing metric: {feature}"
            )

        value = metrics[feature]

        if isinstance(value, bool):

            raise ValueError(
                f"Invalid metric: {feature}"
            )

        try:

            value = float(value)

        except (TypeError, ValueError):

            raise ValueError(
                f"{feature} must be numerical."
            )

        if not math.isfinite(value) or value < 0:

            raise ValueError(
                f"Invalid metric value: {feature}"
            )

        if feature in [
            "cpu_usage",
            "memory_usage",
            "disk_usage",
            "error_rate"
        ] and value > 100:

            raise ValueError(
                f"{feature} must be between 0 and 100."
            )

        clean_metrics[feature] = value

    return clean_metrics


# ---------------------------------------------------
# 3. Validate historical observations
# ---------------------------------------------------

def validate_history(history):

    if not isinstance(history, list):

        raise ValueError(
            "Metrics history must be a list."
        )

    if not 10 <= len(history) <= 1440:

        raise ValueError(
            "Provide between 10 and 1440 observations."
        )

    validated = []

    previous_timestamp = None

    for observation in history:

        metrics = validate_metrics(observation)

        timestamp = observation.get("timestamp")

        if not isinstance(timestamp, str):

            raise ValueError(
                "Each observation requires a timestamp."
            )

        current_timestamp = datetime.fromisoformat(
            timestamp.replace("Z", "+00:00")
        )

        if current_timestamp.tzinfo is None:

            raise ValueError(
                "Timestamps must include a timezone."
            )

        if previous_timestamp is not None:

            interval = (
                current_timestamp - previous_timestamp
            ).total_seconds()

            if interval != 60:

                raise ValueError(
                    "Observations must be consecutive "
                    "and one minute apart."
                )

        previous_timestamp = current_timestamp

        validated.append(metrics)

    return validated


# ---------------------------------------------------
# 4. Safe module execution
# ---------------------------------------------------

def safe_execute(function, *args, **kwargs):

    try:

        result = function(*args, **kwargs)

        return {
            "status": "success",
            "result": result
        }

    except Exception as error:

        logger.warning(
            "%s failed: %s",
            getattr(function, "__name__", type(function).__name__),
            type(error).__name__
        )

        return {
            "status": "error",
            "result": None,
            "error_type": type(error).__name__,
            "message": "Intelligence module unavailable."
        }


def skipped(message):

    return {
        "status": "skipped",
        "result": None,
        "message": message
    }


# ---------------------------------------------------
# 5. Hindsight retrieval
# ---------------------------------------------------

def retrieve_memory(error_log):

    from backend.memory.hindsight_client import (
        recall_incidents
    )

    memories = recall_incidents(error_log)

    memories = [
        redact_text(memory)
        for memory in memories
    ]

    return list(dict.fromkeys(memories))


# ---------------------------------------------------
# 6. Groq analysis
# ---------------------------------------------------

def generate_ai_analysis(
    error_log,
    ml_context,
    memories
):

    from backend.agents.incident_agent import (
        analyze_incident
    )

    enriched_log = (
        error_log
        + "\n\nML OBSERVATIONS:\n"
        + json.dumps(ml_context)
    )

    analysis = analyze_incident(
        error_log=enriched_log,
        memories=memories
    )

    if not isinstance(analysis, dict):

        raise ValueError(
            "AI returned an invalid response."
        )

    analysis["memory_count"] = len(memories)

    analysis["memory_context_provided"] = bool(
        memories
    )

    analysis["memory_used"] = (
        bool(memories)
        and analysis.get("memory_used") is True
    )

    analysis["historical_memories"] = memories

    analysis["requires_human_review"] = True

    return analysis


# ---------------------------------------------------
# 7. Calculate final severity
# ---------------------------------------------------

def calculate_severity(ml_severity, ai_analysis):

    levels = []

    for module in [ml_severity, ai_analysis]:

        if module["status"] == "success":

            severity = str(
                module["result"].get("severity", "")
            ).title()

            if severity in SEVERITY_RANK:

                levels.append(severity)

    if not levels:

        return "Unknown"

    return max(
        levels,
        key=lambda level: SEVERITY_RANK[level]
    )


# ---------------------------------------------------
# 8. Generate alerts
# ---------------------------------------------------

def generate_alerts(
    anomaly,
    severity,
    failure
):

    alerts = []

    if anomaly["status"] == "success":

        if anomaly["result"]["is_anomaly"]:

            alerts.append({
                "type": "ANOMALY",
                "priority": "High",
                "message": "Abnormal behaviour detected."
            })

    if severity in ["High", "Critical"]:

        alerts.append({
            "type": "INCIDENT_SEVERITY",
            "priority": severity,
            "message": f"{severity} severity incident."
        })

    if failure["status"] == "success":

        result = failure["result"]

        if result["early_warning"]:

            alerts.append({
                "type": "FUTURE_FAILURE",
                "priority": result["risk_level"],
                "failure_risk": result["failure_risk"],
                "prediction_horizon_minutes": 15,
                "message": "Elevated estimated failure risk."
            })

    return alerts


# ---------------------------------------------------
# 9. Main unified intelligence engine
# ---------------------------------------------------

def analyze_system(
    error_log,
    metrics=None,
    metrics_history=None,
    use_memory=True,
    ongoing_failure=None
):

    start = perf_counter()

    if not isinstance(error_log, str):

        raise ValueError(
            "Error log must be a string."
        )

    if not error_log.strip():

        raise ValueError(
            "Error log cannot be empty."
        )

    if len(error_log) > 20000:

        raise ValueError(
            "Error log exceeds maximum length."
        )

    if not isinstance(use_memory, bool):

        raise ValueError(
            "use_memory must be a boolean."
        )

    error_log = redact_text(error_log)

    if metrics is not None:

        metrics = validate_metrics(metrics)

    # Incident classification

    classification = safe_execute(
        predict_incident,
        error_log
    )

    # Anomaly detection and severity

    if metrics is not None:

        anomaly = safe_execute(
            detect_anomaly,
            metrics
        )

        severity = safe_execute(
            predict_severity,
            metrics
        )

    else:

        anomaly = skipped("Metrics not provided.")

        severity = skipped("Metrics not provided.")

    # Future failure prediction

    if (
        metrics_history is not None
        and ongoing_failure is False
    ):

        history = validate_history(metrics_history)

        failure = safe_execute(
            predict_failure,
            history
        )

    else:

        failure = skipped(
            "Valid historical metrics and confirmation "
            "of no ongoing failure are required."
        )

    # Prepare ML context

    ml_context = {
        "classification": classification,
        "anomaly_detection": anomaly,
        "severity_prediction": severity,
        "failure_prediction": failure
    }

    # Retrieve historical memories

    memories = []

    if use_memory:

        memory_result = safe_execute(
            retrieve_memory,
            error_log
        )

        if memory_result["status"] == "success":

            memories = memory_result["result"]

    else:

        memory_result = skipped(
            "Memory disabled."
        )

    # AI remains available if Hindsight fails

    ai_analysis = safe_execute(
        generate_ai_analysis,
        error_log,
        ml_context,
        memories
    )

    # Calculate final severity

    final_severity = calculate_severity(
        severity,
        ai_analysis
    )

    alerts = generate_alerts(
        anomaly,
        final_severity,
        failure
    )

    module_status = {
        "incident_classifier": classification["status"],
        "anomaly_detector": anomaly["status"],
        "severity_predictor": severity["status"],
        "failure_predictor": failure["status"],
        "hindsight": memory_result["status"],
        "ai_engine": ai_analysis["status"]
    }

    statuses = list(module_status.values())

    if "success" not in statuses:

        status = "failed"

    elif "error" in statuses:

        status = "partial"

    else:

        status = "completed"

    return {
        "analysis_id": str(uuid4()),

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "status": status,

        "final_severity": final_severity,

        "ml_analysis": ml_context,

        "ai_analysis": ai_analysis,

        "memory_status": memory_result["status"],

        "memory_count": len(memories),

        "historical_memories": memories,

        "alerts": alerts,

        "alert_count": len(alerts),

        "module_status": module_status,

        "requires_human_review": True,

        "automatic_resolution": False,

        "ml_data_source": "synthetic_training_data",
        "ai_provider": "local_rules" if os.getenv("RECALLOPS_MODE", "demo") == "demo" else "groq",
        "memory_provider": "local_demo" if os.getenv("RECALLOPS_MODE", "demo") == "demo" else "hindsight",

        "processing_time_seconds": round(
            perf_counter() - start,
            3
        )
    }


# ---------------------------------------------------
# 10. Test the unified engine
# ---------------------------------------------------

if __name__ == "__main__":

    from datetime import timedelta
    from dotenv import load_dotenv

    load_dotenv()

    now = datetime.now(timezone.utc)

    history = []

    for i in range(10):

        history.append({
            "timestamp": (
                now - timedelta(minutes=9 - i)
            ).isoformat(),

            "cpu_usage": 45 + i * 3,
            "memory_usage": 55 + i * 2,
            "disk_usage": 60,
            "network_latency": 60 + i * 10,
            "error_rate": 1 + i * 1.5,
            "response_time": 550 + i * 250,
            "active_connections": 60 + i * 40,
            "request_count": 1500
        })

    result = analyze_system(
        error_log=(
            "WARNING: PostgreSQL connection pool "
            "nearing exhaustion. Database latency "
            "and connection waiting times increasing."
        ),

        metrics=history[-1],

        metrics_history=history,

        use_memory=True,

        ongoing_failure=False
    )

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )