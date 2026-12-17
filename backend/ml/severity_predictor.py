from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)

from backend.ml.preprocessing import (
    NUMERIC_FEATURES,
    load_dataset,
    clean_dataset,
    prepare_severity_data
)


MODEL_DIR = Path(__file__).resolve().parent / "saved_models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "severity_predictor.joblib"


def train_severity_predictor():

    print("=" * 60)
    print("RecallOps AI - Severity Prediction")
    print("=" * 60)

    # Step 1: Load and clean dataset

    df = clean_dataset(load_dataset())

    # Step 2: Prepare training and testing data

    X_train, X_test, y_train, y_test = (
        prepare_severity_data(df)
    )

    print(f"\nTraining records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    # Step 3: Create Random Forest model

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    # Step 4: Train model

    print("\nTraining severity prediction model...")

    model.fit(X_train, y_train)

    # Step 5: Generate predictions

    predictions = model.predict(X_test)

    # Step 6: Evaluate model

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro"
    )

    print(f"\nAccuracy: {accuracy * 100:.2f}%")

    print(f"Macro F1 Score: {macro_f1:.4f}")

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0
        )
    )

    print("\nConfusion Matrix:")

    print(
        confusion_matrix(
            y_test,
            predictions,
            labels=model.classes_
        )
    )

    print("\nClass Order:")
    print(model.classes_)

    # Step 7: Feature importance

    importance = pd.DataFrame({
        "feature": NUMERIC_FEATURES,
        "importance": model.feature_importances_
    })

    importance = importance.sort_values(
        by="importance",
        ascending=False
    )

    print("\nFeature Importance:")

    print(importance.to_string(index=False))

    # Step 8: Save model

    joblib.dump(model, MODEL_PATH)

    print(f"\nModel saved successfully:\n{MODEL_PATH}")

    return model


def predict_severity(metrics):

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Severity model not found. Train it first."
        )

    missing_features = [
        feature
        for feature in NUMERIC_FEATURES
        if feature not in metrics
    ]

    if missing_features:

        raise ValueError(
            f"Missing metrics: {missing_features}"
        )

    input_data = pd.DataFrame(
        [metrics],
        columns=NUMERIC_FEATURES
    )

    input_data = input_data.apply(
        pd.to_numeric,
        errors="raise"
    )

    if not np.isfinite(input_data.to_numpy()).all():

        raise ValueError(
            "Metrics must contain finite numeric values."
        )

    model = joblib.load(MODEL_PATH)

    prediction = model.predict(input_data)[0]

    probabilities = model.predict_proba(input_data)[0]

    priority_map = {
        "Low": "Routine Monitoring",
        "Medium": "Investigation Required",
        "High": "High Priority",
        "Critical": "Immediate Attention"
    }

    return {
        "severity": str(prediction),

        "confidence": round(
            float(max(probabilities)) * 100,
            2
        ),

        "priority": priority_map[str(prediction)],

        "class_probabilities": {
            str(label): round(
                float(probability) * 100,
                2
            )

            for label, probability in zip(
                model.classes_,
                probabilities
            )
        },

        "requires_human_review": True
    }


if __name__ == "__main__":

    train_severity_predictor()

    normal_metrics = {
        "cpu_usage": 35,
        "memory_usage": 45,
        "disk_usage": 50,
        "network_latency": 40,
        "error_rate": 0.5,
        "response_time": 150,
        "active_connections": 40,
        "request_count": 800
    }

    medium_metrics = {
        "cpu_usage": 85,
        "memory_usage": 65,
        "disk_usage": 70,
        "network_latency": 90,
        "error_rate": 1,
        "response_time": 800,
        "active_connections": 80,
        "request_count": 1200
    }

    high_metrics = {
        "cpu_usage": 95,
        "memory_usage": 65,
        "disk_usage": 70,
        "network_latency": 90,
        "error_rate": 1.5,
        "response_time": 2000,
        "active_connections": 90,
        "request_count": 1600
    }

    critical_metrics = {
        "cpu_usage": 55,
        "memory_usage": 65,
        "disk_usage": 70,
        "network_latency": 80,
        "error_rate": 85,
        "response_time": 4800,
        "active_connections": 450,
        "request_count": 1900
    }

    scenarios = {
        "Normal System": normal_metrics,
        "Moderate Incident": medium_metrics,
        "High Severity Incident": high_metrics,
        "Critical Incident": critical_metrics
    }

    print("\n" + "=" * 60)
    print("SAMPLE SEVERITY PREDICTIONS")
    print("=" * 60)

    for name, metrics in scenarios.items():

        result = predict_severity(metrics)

        print(f"\nScenario: {name}")

        print(f"Severity: {result['severity']}")

        print(f"Confidence: {result['confidence']}%")

        print(f"Priority: {result['priority']}")