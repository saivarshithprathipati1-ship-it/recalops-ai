from pathlib import Path

import pandas as pd

from sklearn.model_selection import train_test_split


ROOT_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = ROOT_DIR / "data" / "incidents.csv"


NUMERIC_FEATURES = [
    "cpu_usage",
    "memory_usage",
    "disk_usage",
    "network_latency",
    "error_rate",
    "response_time",
    "active_connections",
    "request_count"
]


def load_dataset():

    if not DATASET_PATH.exists():

        raise FileNotFoundError(
            "Dataset not found. Run generate_dataset.py first."
        )

    df = pd.read_csv(DATASET_PATH)

    return df


def clean_dataset(df):

    df = df.copy()

    required_columns = NUMERIC_FEATURES + [
        "error_log",
        "incident_type",
        "severity",
        "is_anomaly",
        "failure"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    for column in NUMERIC_FEATURES:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = df.dropna(subset=required_columns)

    df["error_log"] = (
        df["error_log"]
        .astype(str)
        .str.strip()
    )

    df = df[df["error_log"] != ""]

    df = df.drop_duplicates(
        subset=required_columns
    )

    return df.reset_index(drop=True)


def prepare_classification_data(df):

    X = df["error_log"]

    y = df["incident_type"]

    return train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )


def prepare_severity_data(df):

    X = df[NUMERIC_FEATURES]

    y = df["severity"]

    return train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )


def prepare_anomaly_data(df):

    X = df[NUMERIC_FEATURES]

    y = df["is_anomaly"]

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42,
            stratify=y
        )
    )

    # Train anomaly detection using normal records only

    X_train_normal = X_train[y_train == 0]

    return X_train_normal, X_test, y_test


if __name__ == "__main__":

    print("=" * 50)
    print("RecallOps AI - Data Preprocessing")
    print("=" * 50)

    df = load_dataset()

    print(f"\nOriginal records: {len(df)}")

    df = clean_dataset(df)

    print(f"Cleaned records: {len(df)}")

    print(f"Missing values: {df.isnull().sum().sum()}")

    X_train, X_test, y_train, y_test = (
        prepare_classification_data(df)
    )

    print("\nIncident Classification:")

    print(f"Training records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    X_train, X_test, y_train, y_test = (
        prepare_severity_data(df)
    )

    print("\nSeverity Prediction:")

    print(f"Training records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    X_normal, X_test, y_test = (
        prepare_anomaly_data(df)
    )

    print("\nAnomaly Detection:")

    print(f"Normal training records: {len(X_normal)}")
    print(f"Testing records: {len(X_test)}")

    print("\nData preprocessing completed successfully!")