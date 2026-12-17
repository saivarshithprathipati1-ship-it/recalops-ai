from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = DATA_DIR / "system_metrics.csv"

PREDICTION_HORIZON = 15


def generate_timeseries(num_records=20000):

    if num_records <= PREDICTION_HORIZON + 100:
        raise ValueError("Not enough records.")

    rng = np.random.default_rng(42)

    timestamps = pd.date_range(
        end=pd.Timestamp.now(tz="UTC"),
        periods=num_records,
        freq="min"
    )

    # Generate normal system behaviour

    cpu = rng.normal(35, 7, num_records)

    memory = rng.normal(45, 6, num_records)

    disk = rng.normal(50, 5, num_records)

    latency = rng.normal(50, 10, num_records)

    error_rate = rng.uniform(0, 1, num_records)

    response_time = rng.normal(150, 25, num_records)

    connections = rng.normal(60, 10, num_records)

    requests = rng.integers(500, 2000, num_records)

    failure = np.zeros(num_records, dtype=int)

    failure_type = np.full(
        num_records,
        "Normal",
        dtype=object
    )

    # Simulate separate failure episodes

    failure_events = [
        "CPU Overload",
        "Memory Leak",
        "Database Failure",
        "Network Failure",
        "Disk Failure",
        "Application Failure"
    ]

    position = 100

    event_count = 0

    while position < num_records - 60:

        incident = rng.choice(failure_events)

        duration = int(rng.integers(25, 46))

        failure_duration = int(rng.integers(3, 9))

        failure_start = position + duration

        failure_end = failure_start + failure_duration

        # Simulate gradual degradation

        for step in range(duration + failure_duration):

            index = position + step

            progress = min(
                (step + 1) / duration,
                1.0
            )

            failure_type[index] = incident

            if incident == "CPU Overload":

                cpu[index] += 60 * progress

            elif incident == "Memory Leak":

                memory[index] += 52 * progress

            elif incident == "Database Failure":

                connections[index] += 400 * progress

            elif incident == "Network Failure":

                latency[index] += 1800 * progress

            elif incident == "Disk Failure":

                disk[index] += 48 * progress

            elif incident == "Application Failure":

                error_rate[index] += 65 * progress

            response_time[index] += 3500 * progress

            error_rate[index] += 20 * progress

        # Mark actual failure period

        failure[failure_start:failure_end] = 1

        event_count += 1

        # Leave a normal recovery period

        position = failure_end + int(
            rng.integers(80, 200)
        )

    # Create the dataset

    df = pd.DataFrame({

        "timestamp": timestamps,

        "cpu_usage": np.clip(cpu, 0, 100),

        "memory_usage": np.clip(memory, 0, 100),

        "disk_usage": np.clip(disk, 0, 100),

        "network_latency": np.maximum(latency, 0),

        "error_rate": np.clip(error_rate, 0, 100),

        "response_time": np.maximum(response_time, 0),

        "active_connections": np.maximum(
            connections, 0
        ).astype(int),

        "request_count": requests,

        "failure_type": failure_type,

        "failure": failure
    })

    # Create future failure labels
    # 1 = failure occurs in the next 15 minutes
    # 0 = no failure occurs in that period

    future_failure = np.zeros(
        num_records,
        dtype=int
    )

    for i in range(num_records - PREDICTION_HORIZON):

        future_window = failure[
            i + 1:i + PREDICTION_HORIZON + 1
        ]

        future_failure[i] = int(
            future_window.max() == 1
        )

    df["failure_next_15min"] = future_failure

    # Remove records without a complete future window

    df = df.iloc[:-PREDICTION_HORIZON].copy()

    # Round numerical measurements

    numeric_columns = [
        "cpu_usage",
        "memory_usage",
        "disk_usage",
        "network_latency",
        "error_rate",
        "response_time"
    ]

    df[numeric_columns] = df[numeric_columns].round(2)

    df.to_csv(OUTPUT_PATH, index=False)

    print("=" * 60)

    print("RecallOps AI - Time-Series Dataset")

    print("=" * 60)

    print("\nDataset generated successfully!")

    print(f"\nTotal records: {len(df)}")

    print(f"Total columns: {len(df.columns)}")

    print(f"Simulated failure events: {event_count}")

    print("\nCurrent Failure Distribution:")

    print(df["failure"].value_counts())

    print("\nFuture Failure Distribution:")

    print(df["failure_next_15min"].value_counts())

    print("\nMissing Values:")

    print(df.isnull().sum())

    print(f"\nDataset saved to:\n{OUTPUT_PATH}")

    return df


if __name__ == "__main__":

    generate_timeseries(20000)