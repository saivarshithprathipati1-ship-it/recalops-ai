from pathlib import Path

import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)

from backend.ml.preprocessing import (
    load_dataset,
    clean_dataset,
    prepare_classification_data
)


MODEL_DIR = Path(__file__).resolve().parent / "saved_models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "incident_classifier.joblib"


def train_classifier():

    print("=" * 60)
    print("RecallOps AI - Incident Classification")
    print("=" * 60)

    # Step 1: Load and clean dataset

    df = clean_dataset(load_dataset())

    # Step 2: Split training and testing data

    X_train, X_test, y_train, y_test = (
        prepare_classification_data(df)
    )

    print(f"\nTraining records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    # Step 3: Create ML pipeline

    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                max_features=5000
            )
        ),

        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=42
            )
        )
    ])

    # Step 4: Train the model

    print("\nTraining incident classifier...")

    model.fit(X_train, y_train)

    # Step 5: Generate predictions

    predictions = model.predict(X_test)

    # Step 6: Evaluate the model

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

    # Step 7: Save trained model

    joblib.dump(model, MODEL_PATH)

    print(f"\nModel saved successfully:\n{MODEL_PATH}")

    return model


def predict_incident(error_log):

    if not isinstance(error_log, str) or not error_log.strip():

        raise ValueError("Error log cannot be empty.")

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Classifier not found. Train the model first."
        )

    model = joblib.load(MODEL_PATH)

    prediction = model.predict([error_log])[0]

    probabilities = model.predict_proba([error_log])[0]

    confidence = float(max(probabilities))

    return {
        "incident_type": str(prediction),
        "confidence": round(confidence * 100, 2),

        "class_probabilities": {
            str(label): round(float(probability) * 100, 2)

            for label, probability in zip(
                model.classes_,
                probabilities
            )
        }
    }


if __name__ == "__main__":

    train_classifier()

    sample_logs = [
        "ERROR: PostgreSQL connection pool exhausted",

        "WARNING: CPU utilization reached 98 percent",

        "ERROR: Application heap memory exhausted",

        "ERROR: Network connection timeout",

        "ERROR: Storage write operation failed",

        "ERROR: HTTP 500 internal server error",

        "INFO: All services operating normally"
    ]

    print("\n" + "=" * 60)

    print("SAMPLE INCIDENT PREDICTIONS")

    print("=" * 60)

    for log in sample_logs:

        result = predict_incident(log)

        print(f"\nLog: {log}")

        print(f"Prediction: {result['incident_type']}")

        print(f"Confidence: {result['confidence']}%")