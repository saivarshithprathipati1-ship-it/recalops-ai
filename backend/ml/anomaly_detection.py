from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest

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
    prepare_anomaly_data
)


MODEL_DIR = Path(__file__).resolve().parent / "saved_models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "anomaly_detector.joblib"


def train_anomaly_detector():

    print("=" * 60)
    print("RecallOps AI - Anomaly Detection")
    print("=" * 60)

    # Step 1: Load dataset

    df = clean_dataset(load_dataset())

    # Step 2: Prepare training and testing data

    X_train, X_test, y_test = prepare_anomaly_data(df)

    print(f"\nNormal training records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    # Step 3: Create Isolation Forest model

    model = IsolationForest(
        n_estimators=200,
        contamination=0.05,
        random_state=42,
        n_jobs=-1
    )

    # Step 4: Train the model

    print("\nTraining anomaly detection model...")

    model.fit(X_train)

    # Step 5: Generate predictions

    raw_predictions = model.predict(X_test)

    # Isolation Forest returns:
    #  1 = Normal
    # -1 = Anomaly

    predictions = np.where(
        raw_predictions == -1,
        1,
        0
    )

    # Step 6: Evaluate the model

    accuracy = accuracy_score(y_test, predictions)

    f1 = f1_score(
        y_test,
        predictions,
        zero_division=0
    )

    print(f"\nAccuracy: {accuracy * 100:.2f}%")

    print(f"Anomaly F1 Score: {f1:.4f}")

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=["Normal", "Anomaly"],
            zero_division=0
        )
    )

    print("\nConfusion Matrix:")

    print(
        confusion_matrix(
            y_test,
            predictions,
            labels=[0, 1]
        )
    )

    # Step 7: Save model

    joblib.dump(model, MODEL_PATH)

    print(f"\nModel saved successfully:\n{MODEL_PATH}")

    return model


def detect_anomaly(metrics):

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Anomaly detector not found. Train it first."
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

    score = float(
        model.decision_function(input_data)[0]
    )

    is_anomaly = bool(prediction == -1)

    return {
        "is_anomaly": is_anomaly,

        "status": (
            "Anomaly Detected"
            if is_anomaly
            else "Normal"
        ),

        "anomaly_score": round(-score, 4),

        "requires_investigation": is_anomaly
    }


if __name__ == "__main__":

    train_anomaly_detector()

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

    abnormal_metrics = {
        "cpu_usage": 98,
        "memory_usage": 96,
        "disk_usage": 92,
        "network_latency": 1500,
        "error_rate": 65,
        "response_time": 4500,
        "active_connections": 480,
        "request_count": 1800
    }

    print("\n" + "=" * 60)
    print("SAMPLE ANOMALY PREDICTIONS")
    print("=" * 60)

    print("\nNormal System Metrics:")

    print(detect_anomaly(normal_metrics))

    print("\nAbnormal System Metrics:")

    print(detect_anomaly(abnormal_metrics))