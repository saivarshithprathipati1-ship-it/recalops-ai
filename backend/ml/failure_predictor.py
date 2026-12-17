from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import GradientBoostingClassifier

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
    average_precision_score
)

from backend.ml.preprocessing import NUMERIC_FEATURES


ROOT_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = ROOT_DIR / "data" / "system_metrics.csv"

MODEL_DIR = Path(__file__).resolve().parent / "saved_models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "failure_predictor.joblib"

TARGET = "failure_next_15min"

WINDOW_SIZE = 10

PREDICTION_HORIZON = 15


def engineer_features(df):

    df = df.copy()

    features = df[NUMERIC_FEATURES].apply(
        pd.to_numeric,
        errors="raise"
    )

    if not np.isfinite(features.to_numpy()).all():
        raise ValueError("Invalid numerical metrics.")

    for column in NUMERIC_FEATURES:

        values = features[column]

        # Rolling average

        features[f"{column}_mean_5"] = (
            values.rolling(5).mean()
        )

        features[f"{column}_mean_10"] = (
            values.rolling(10).mean()
        )

        # Rolling standard deviation

        features[f"{column}_std_5"] = (
            values.rolling(5).std()
        )

        # Change from five minutes earlier

        features[f"{column}_change_5"] = (
            values.diff(5)
        )

    return features


def train_failure_predictor():

    print("=" * 60)
    print("RecallOps AI - Future Failure Prediction")
    print("=" * 60)

    if not DATASET_PATH.exists():

        raise FileNotFoundError(
            "Run generate_timeseries.py first."
        )

    # Step 1: Load sequential dataset

    df = pd.read_csv(DATASET_PATH)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True
    )

    df = df.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    # Verify one-minute observations

    intervals = df["timestamp"].diff().dropna()

    if not intervals.eq(
        pd.Timedelta(minutes=1)
    ).all():

        raise ValueError(
            "Dataset must contain consecutive "
            "one-minute observations."
        )

    # Step 2: Feature engineering

    features = engineer_features(df)

    valid_rows = (
        features.notna().all(axis=1)
        & df[TARGET].notna()
        & df["failure"].eq(0)
    )

    # Step 3: Chronological split
    # Leave a 15-minute gap to prevent
    # overlapping future labels.

    split_index = int(len(df) * 0.80)

    train_mask = (
        valid_rows
        & (df.index < split_index - PREDICTION_HORIZON)
    )

    test_mask = (
        valid_rows
        & (df.index >= split_index)
    )

    X_train = features.loc[train_mask]

    y_train = df.loc[train_mask, TARGET]

    X_test = features.loc[test_mask]

    y_test = df.loc[test_mask, TARGET]

    if y_train.nunique() < 2 or y_test.nunique() < 2:

        raise ValueError(
            "Training and testing sets need both classes."
        )

    print(f"\nTraining records: {len(X_train)}")

    print(f"Testing records: {len(X_test)}")

    print(f"Total ML features: {X_train.shape[1]}")

    print("\nTraining label distribution:")

    print(y_train.value_counts())

    # Step 4: Create Gradient Boosting model

    model = GradientBoostingClassifier(
        n_estimators=150,
        learning_rate=0.05,
        max_depth=3,
        subsample=0.8,
        random_state=42
    )

    # Step 5: Train model

    print("\nTraining failure prediction model...")

    model.fit(X_train, y_train)

    # Step 6: Evaluate model

    predictions = model.predict(X_test)

    probabilities = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    f1 = f1_score(
        y_test,
        predictions,
        zero_division=0
    )

    auc = roc_auc_score(
        y_test,
        probabilities
    )

    average_precision = average_precision_score(
        y_test,
        probabilities
    )

    print(f"\nAccuracy: {accuracy * 100:.2f}%")

    print(f"Failure F1 Score: {f1:.4f}")

    print(f"ROC-AUC Score: {auc:.4f}")

    print(
        f"Average Precision: {average_precision:.4f}"
    )

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=[
                "No Future Failure",
                "Future Failure"
            ],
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

    # Step 7: Feature importance

    importance = pd.DataFrame({

        "feature": X_train.columns,

        "importance": model.feature_importances_

    }).sort_values(
        "importance",
        ascending=False
    )

    print("\nTop 10 Important Features:")

    print(
        importance.head(10).to_string(index=False)
    )

    # Step 8: Save trained model

    model_bundle = {

        "model": model,

        "features": list(X_train.columns),

        "window_size": WINDOW_SIZE,

        "prediction_horizon": PREDICTION_HORIZON

    }

    joblib.dump(model_bundle, MODEL_PATH)

    print(f"\nModel saved successfully:\n{MODEL_PATH}")

    return model


def predict_failure(metrics_history):

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Failure prediction model not found."
        )

    if len(metrics_history) < WINDOW_SIZE:

        raise ValueError(
            f"At least {WINDOW_SIZE} observations "
            "are required."
        )

    df = pd.DataFrame(metrics_history)

    missing_features = [

        feature

        for feature in NUMERIC_FEATURES

        if feature not in df.columns

    ]

    if missing_features:

        raise ValueError(
            f"Missing metrics: {missing_features}"
        )

    # Observations must be supplied in chronological
    # order, one minute apart.

    features = engineer_features(df)

    bundle = joblib.load(MODEL_PATH)

    model = bundle["model"]

    latest_features = features.iloc[[-1]]

    latest_features = latest_features[
        bundle["features"]
    ]

    probability = float(
        model.predict_proba(latest_features)[0][1]
    )

    risk_percentage = round(
        probability * 100,
        2
    )

    if probability >= 0.80:

        risk_level = "Critical"

    elif probability >= 0.60:

        risk_level = "High"

    elif probability >= 0.30:

        risk_level = "Medium"

    else:

        risk_level = "Low"

    return {

        "failure_risk": risk_percentage,

        "risk_level": risk_level,

        "prediction_horizon_minutes": 15,

        "early_warning": probability >= 0.60,

        "observations_analyzed": len(df),

        "requires_human_review": True,

        "model_type": "Gradient Boosting"

    }


if __name__ == "__main__":

    import json

    train_failure_predictor()

    normal_history = []

    degrading_history = []

    for i in range(10):

        normal_history.append({

            "cpu_usage": 35 + i * 0.2,

            "memory_usage": 45 + i * 0.1,

            "disk_usage": 50,

            "network_latency": 45,

            "error_rate": 0.5,

            "response_time": 150,

            "active_connections": 60,

            "request_count": 1000

        })

        degrading_history.append({

            "cpu_usage": 40 + i * 5,

            "memory_usage": 45,

            "disk_usage": 50,

            "network_latency": 50,

            "error_rate": 3 + i * 1.5,

            "response_time": 700 + i * 250,

            "active_connections": 60,

            "request_count": 1000

        })

    print("\nNORMAL SYSTEM PREDICTION:")

    print(
        json.dumps(
            predict_failure(normal_history),
            indent=4
        )
    )

    print("\nDEGRADING SYSTEM PREDICTION:")

    print(
        json.dumps(
            predict_failure(degrading_history),
            indent=4
        )
    )