import json
from pathlib import Path

import joblib
import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from backend.ml.preprocessing import (
    load_dataset,
    clean_dataset,
    NUMERIC_FEATURES
)


ROOT_DIR = Path(__file__).resolve().parents[2]

BASELINE_PATH = (
    ROOT_DIR
    / "backend"
    / "ml"
    / "saved_models"
    / "anomaly_detector.joblib"
)

REPORT_DIR = ROOT_DIR / "reports"

CANDIDATE_PATH = (
    REPORT_DIR / "anomaly_detector_candidate.joblib"
)

REPORT_PATH = (
    REPORT_DIR / "anomaly_tuning.json"
)


# 1. Calculate model metrics

def evaluate_model(model, X, y):

    predictions = np.where(
        model.predict(X) == -1,
        1,
        0
    )

    return {
        "accuracy": round(
            accuracy_score(y, predictions) * 100, 2
        ),

        "precision": round(
            precision_score(
                y,
                predictions,
                zero_division=0
            ) * 100, 2
        ),

        "recall": round(
            recall_score(
                y,
                predictions,
                zero_division=0
            ) * 100, 2
        ),

        "f1_score": round(
            f1_score(
                y,
                predictions,
                zero_division=0
            ) * 100, 2
        ),

        "confusion_matrix": confusion_matrix(
            y,
            predictions,
            labels=[0, 1]
        ).tolist()
    }


# 2. Tune anomaly detection model

def tune_anomaly_detector():

    print("=" * 60)
    print("RecallOPS AI - Anomaly Model Optimization")
    print("=" * 60)

    df = clean_dataset(load_dataset())

    X = df[NUMERIC_FEATURES]

    y = df["is_anomaly"]

    # Preserve original test split.

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42,
            stratify=y
        )
    )

    # Separate validation data for tuning.

    X_fit, X_val, y_fit, y_val = (
        train_test_split(
            X_train,
            y_train,
            test_size=0.20,
            random_state=42,
            stratify=y_train
        )
    )

    # Train only on normal observations.

    X_normal = X_fit[y_fit == 0]

    print(f"\nNormal training records: {len(X_normal)}")
    print(f"Validation records: {len(X_val)}")
    print(f"Test records: {len(X_test)}")

    configurations = [
        0.03,
        0.05,
        0.10,
        0.15,
        0.20,
        0.25,
        0.30
    ]

    best_model = None
    best_config = None
    best_score = (-1, -1, -1)

    trials = []

    # 3. Evaluate hyperparameters on validation data

    for contamination in configurations:

        model = IsolationForest(
            n_estimators=200,
            contamination=contamination,
            random_state=42,
            n_jobs=-1
        )

        model.fit(X_normal)

        metrics = evaluate_model(
            model,
            X_val,
            y_val
        )

        trials.append({
            "contamination": contamination,
            **metrics
        })

        print(
            f"\nContamination: {contamination}"
        )

        print(
            f"Precision: {metrics['precision']}%"
        )

        print(
            f"Recall: {metrics['recall']}%"
        )

        print(
            f"F1: {metrics['f1_score']}%"
        )

        score = (
            metrics["f1_score"],
            metrics["recall"],
            metrics["precision"]
        )

        if score > best_score:

            best_score = score
            best_model = model
            best_config = contamination

    # 4. Compare with existing model

    baseline_model = joblib.load(
        BASELINE_PATH
    )

    baseline_metrics = evaluate_model(
        baseline_model,
        X_test,
        y_test
    )

    candidate_metrics = evaluate_model(
        best_model,
        X_test,
        y_test
    )

    improvement = round(
        candidate_metrics["f1_score"]
        - baseline_metrics["f1_score"],
        2
    )

    # 5. Save candidate separately

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(
        best_model,
        CANDIDATE_PATH
    )

    report = {
        "data_source": "synthetic",

        "test_set": (
            "Previously evaluated original test split"
        ),

        "selected_contamination": best_config,

        "validation_trials": trials,

        "baseline": baseline_metrics,

        "candidate": candidate_metrics,

        "f1_improvement_percentage_points": improvement,

        "candidate_saved": True,

        "production_model_replaced": False
    }

    with REPORT_PATH.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    print("\n" + "=" * 60)
    print("MODEL COMPARISON")
    print("=" * 60)

    print("\nBaseline model:")

    print(json.dumps(
        baseline_metrics,
        indent=4
    ))

    print("\nOptimized candidate:")

    print(json.dumps(
        candidate_metrics,
        indent=4
    ))

    print(
        f"\nSelected contamination: {best_config}"
    )

    print(
        f"F1 improvement: {improvement} percentage points"
    )

    print(
        f"\nCandidate saved: {CANDIDATE_PATH}"
    )

    print(
        f"\nReport saved: {REPORT_PATH}"
    )

    if improvement > 0:

        print(
            "\nCandidate improved F1. "
            "Review recall and precision before promotion."
        )

    else:

        print(
            "\nCandidate did not improve F1. "
            "Keep the existing model."
        )

    return report


if __name__ == "__main__":

    tune_anomaly_detector()