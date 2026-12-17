import json
import hashlib
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.exceptions import InconsistentVersionWarning
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
    classification_report,
    roc_auc_score,
    average_precision_score
)

from backend.ml.preprocessing import (
    load_dataset,
    clean_dataset,
    prepare_classification_data,
    prepare_severity_data,
    prepare_anomaly_data
)

from backend.ml.failure_predictor import (
    engineer_features,
    PREDICTION_HORIZON,
    TARGET
)


ROOT_DIR = Path(__file__).resolve().parents[2]

MODEL_DIR = ROOT_DIR / "backend" / "ml" / "saved_models"

REPORT_DIR = ROOT_DIR / "reports"

REPORT_PATH = REPORT_DIR / "ml_evaluation.json"


# 1. Calculate file fingerprint

def file_hash(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


# 2. Load trusted project models

def load_model(filename):

    path = MODEL_DIR / filename

    if not path.exists():

        raise FileNotFoundError(
            f"Model not found: {filename}"
        )

    with warnings.catch_warnings():

        warnings.simplefilter(
            "error",
            InconsistentVersionWarning
        )

        return joblib.load(path)


# 3. Calculate evaluation metrics

def calculate_metrics(
    y_true,
    y_pred,
    labels,
    average="macro"
):

    precision, recall, f1, _ = (
        precision_recall_fscore_support(
            y_true,
            y_pred,
            average=average,
            zero_division=0
        )
    )

    return {
        "test_records": int(len(y_true)),

        "accuracy": round(
            float(
                accuracy_score(y_true, y_pred)
            ) * 100, 2
        ),

        "precision": round(
            float(precision) * 100, 2
        ),

        "recall": round(
            float(recall) * 100, 2
        ),

        "f1_score": round(
            float(f1) * 100, 2
        ),

        "averaging_method": average,

        "labels": [
            str(label)
            for label in labels
        ],

        "confusion_matrix": confusion_matrix(
            y_true,
            y_pred,
            labels=labels
        ).tolist(),

        "classification_report": classification_report(
            y_true,
            y_pred,
            labels=labels,
            output_dict=True,
            zero_division=0
        )
    }


# 4. Evaluate incident classifier

def evaluate_classifier(df):

    _, X_test, _, y_test = (
        prepare_classification_data(df)
    )

    model = load_model(
        "incident_classifier.joblib"
    )

    predictions = model.predict(X_test)

    return calculate_metrics(
        y_test,
        predictions,
        labels=model.classes_,
        average="macro"
    )


# 5. Evaluate anomaly detector

def evaluate_anomaly_detector(df):

    _, X_test, y_test = (
        prepare_anomaly_data(df)
    )

    model = load_model(
        "anomaly_detector.joblib"
    )

    raw_predictions = model.predict(X_test)

    predictions = np.where(
        raw_predictions == -1,
        1,
        0
    )

    return calculate_metrics(
        y_test,
        predictions,
        labels=[0, 1],
        average="binary"
    )


# 6. Evaluate severity predictor

def evaluate_severity_predictor(df):

    _, X_test, _, y_test = (
        prepare_severity_data(df)
    )

    model = load_model(
        "severity_predictor.joblib"
    )

    predictions = model.predict(X_test)

    result = calculate_metrics(
        y_test,
        predictions,
        labels=model.classes_,
        average="macro"
    )

    result["feature_importance"] = {
        str(name): round(float(value), 6)

        for name, value in zip(
            X_test.columns,
            model.feature_importances_
        )
    }

    return result


# 7. Evaluate future failure predictor

def evaluate_failure_predictor():

    dataset_path = ROOT_DIR / "data" / "system_metrics.csv"

    df = pd.read_csv(dataset_path)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True
    )

    df = df.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    intervals = df["timestamp"].diff().dropna()

    if not intervals.eq(
        pd.Timedelta(minutes=1)
    ).all():

        raise ValueError(
            "System metrics must have one-minute intervals."
        )

    features = engineer_features(df)

    split_index = int(len(df) * 0.80)

    valid_rows = (
        features.notna().all(axis=1)
        & df[TARGET].notna()
        & df["failure"].eq(0)
    )

    test_mask = (
        valid_rows
        & (df.index >= split_index)
    )

    bundle = load_model(
        "failure_predictor.joblib"
    )

    model = bundle["model"]

    X_test = features.loc[
        test_mask,
        bundle["features"]
    ]

    y_test = df.loc[
        test_mask,
        TARGET
    ]

    if y_test.nunique() < 2:

        raise ValueError(
            "Evaluation requires both failure classes."
        )

    probabilities = model.predict_proba(
        X_test
    )[:, 1]

    # Match the deployed early-warning threshold.

    threshold = 0.60

    predictions = (
        probabilities >= threshold
    ).astype(int)

    result = calculate_metrics(
        y_test,
        predictions,
        labels=[0, 1],
        average="binary"
    )

    result.update({
        "prediction_horizon_minutes": PREDICTION_HORIZON,

        "decision_threshold": threshold,

        "roc_auc": round(
            float(
                roc_auc_score(
                    y_test,
                    probabilities
                )
            ), 4
        ),

        "average_precision": round(
            float(
                average_precision_score(
                    y_test,
                    probabilities
                )
            ), 4
        )
    })

    return result


# 8. Generate unified evaluation report

def evaluate_all_models():

    df = clean_dataset(load_dataset())

    report = {
        "project": "RecallOPS AI",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "scikit_learn_version": sklearn.__version__,

        "data_source": "synthetic",

        "evaluation_method": (
            "Reconstructed original held-out test splits"
        ),

        "production_validated": False,

        "models": {
            "incident_classifier":
                evaluate_classifier(df),

            "anomaly_detector":
                evaluate_anomaly_detector(df),

            "severity_predictor":
                evaluate_severity_predictor(df),

            "failure_predictor":
                evaluate_failure_predictor()
        },

        "model_fingerprints": {
            path.name: file_hash(path)

            for path in sorted(
                MODEL_DIR.glob("*.joblib")
            )
        }
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPORT_PATH.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    return report


# 9. Execute evaluation

if __name__ == "__main__":

    print("=" * 60)
    print("RecallOPS AI - ML Model Evaluation")
    print("=" * 60)

    report = evaluate_all_models()

    for name, result in report["models"].items():

        print(f"\nModel: {name}")
        print(f"Test records: {result['test_records']}")
        print(f"Accuracy: {result['accuracy']}%")
        print(f"Precision: {result['precision']}%")
        print(f"Recall: {result['recall']}%")
        print(f"F1 Score: {result['f1_score']}%")

    print("\nAll models evaluated successfully.")

    print(f"\nReport saved to: {REPORT_PATH}")