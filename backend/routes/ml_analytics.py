import json
from pathlib import Path

from flask import (
    Blueprint,
    jsonify,
    current_app
)


ml_analytics_bp = Blueprint(
    "ml_analytics",
    __name__,
    url_prefix="/api/ml"
)


ROOT_DIR = Path(__file__).resolve().parents[2]

REPORT_PATH = (
    ROOT_DIR / "reports" / "ml_evaluation.json"
)


# Load actual evaluation report

def load_evaluation_report():

    path = Path(
        current_app.config.get(
            "ML_REPORT_PATH",
            REPORT_PATH
        )
    )

    if not path.is_file():

        raise FileNotFoundError(
            "ML evaluation report not found."
        )

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:

        report = json.load(file)

    if not isinstance(report, dict):

        raise ValueError(
            "Invalid evaluation report."
        )

    if not isinstance(report.get("models"), dict):

        raise ValueError(
            "Model results are missing."
        )

    return report


# GET ALL MODEL METRICS

@ml_analytics_bp.route(
    "/metrics",
    methods=["GET"]
)
def get_ml_metrics():

    try:

        report = load_evaluation_report()

        return jsonify(report), 200

    except FileNotFoundError:

        return jsonify({
            "error": "Evaluation report unavailable",
            "instruction": (
                "Run python -m backend.ml.evaluation"
            )
        }), 503

    except Exception:

        current_app.logger.exception(
            "Unable to read ML evaluation report"
        )

        return jsonify({
            "error": "Unable to retrieve ML metrics"
        }), 500


# GET INDIVIDUAL MODEL METRICS

@ml_analytics_bp.route(
    "/metrics/<model_name>",
    methods=["GET"]
)
def get_model_metrics(model_name):

    try:

        report = load_evaluation_report()

        model = report["models"].get(model_name)

        if model is None:

            return jsonify({
                "error": "Model not found"
            }), 404

        return jsonify({
            "model_name": model_name,
            "generated_at": report.get("generated_at"),
            "data_source": report.get("data_source"),
            "production_validated": report.get(
                "production_validated"
            ),
            "metrics": model
        }), 200

    except FileNotFoundError:

        return jsonify({
            "error": "Evaluation report unavailable"
        }), 503

    except Exception:

        current_app.logger.exception(
            "Unable to retrieve individual model metrics"
        )

        return jsonify({
            "error": "Unable to retrieve model"
        }), 500