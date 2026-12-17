from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)


def generate_dataset(num_records=5000):

    rng = np.random.default_rng(42)

    records = []

    incident_types = [
        "Normal",
        "CPU Overload",
        "Memory Leak",
        "Disk Failure",
        "Network Failure",
        "Database Failure",
        "Application Failure"
    ]

    probabilities = [
        0.40,
        0.10,
        0.10,
        0.10,
        0.10,
        0.10,
        0.10
    ]

    logs = {
        "Normal": [
            "INFO: All services operating normally",
            "INFO: System health check successful"
        ],

        "CPU Overload": [
            "WARNING: CPU utilization exceeds threshold",
            "ERROR: Processor saturation detected"
        ],

        "Memory Leak": [
            "ERROR: Out of memory exception",
            "WARNING: Application heap usage increasing"
        ],

        "Disk Failure": [
            "ERROR: Disk space exhausted",
            "ERROR: Storage write operation failed"
        ],

        "Network Failure": [
            "ERROR: Network connection timeout",
            "WARNING: High packet loss detected"
        ],

        "Database Failure": [
            "ERROR: PostgreSQL connection pool exhausted",
            "ERROR: Database connection timeout"
        ],

        "Application Failure": [
            "ERROR: Application service unavailable",
            "ERROR: HTTP 500 internal server error"
        ]
    }

    timestamps = pd.date_range(
        end=pd.Timestamp.now(tz="UTC"),
        periods=num_records,
        freq="min"
    )

    for i in range(num_records):

        incident = rng.choice(
            incident_types,
            p=probabilities
        )

        cpu = rng.uniform(10, 65)
        memory = rng.uniform(20, 70)
        disk = rng.uniform(15, 75)
        latency = rng.uniform(10, 100)
        error_rate = rng.uniform(0, 2)
        response_time = rng.uniform(50, 300)

        connections = rng.integers(10, 100)
        requests = rng.integers(100, 2000)

        if incident == "CPU Overload":

            cpu = rng.uniform(80, 100)
            response_time = rng.uniform(400, 3000)

        elif incident == "Memory Leak":

            memory = rng.uniform(85, 100)
            response_time = rng.uniform(500, 3500)

        elif incident == "Disk Failure":

            disk = rng.uniform(90, 100)
            error_rate = rng.uniform(10, 60)

        elif incident == "Network Failure":

            latency = rng.uniform(300, 3000)
            response_time = rng.uniform(500, 5000)

        elif incident == "Database Failure":

            connections = rng.integers(150, 500)
            error_rate = rng.uniform(5, 70)
            response_time = rng.uniform(500, 5000)

        elif incident == "Application Failure":

            error_rate = rng.uniform(30, 100)
            response_time = rng.uniform(500, 5000)

        if incident == "Normal":

            severity = "Low"
            is_anomaly = 0
            failure = 0

        else:

            is_anomaly = 1

            if error_rate > 50 or response_time > 3500:

                severity = "Critical"
                failure = 1

            elif (
                cpu > 90
                or memory > 90
                or disk > 95
                or latency > 1000
                or error_rate > 20
                or response_time > 1500
            ):

                severity = "High"
                failure = 0

            else:

                severity = "Medium"
                failure = 0

        record = {
            "timestamp": timestamps[i],

            "cpu_usage": round(cpu, 2),

            "memory_usage": round(memory, 2),

            "disk_usage": round(disk, 2),

            "network_latency": round(latency, 2),

            "error_rate": round(error_rate, 2),

            "response_time": round(response_time, 2),

            "active_connections": int(connections),

            "request_count": int(requests),

            "error_log": rng.choice(logs[incident]),

            "incident_type": incident,

            "severity": severity,

            "is_anomaly": is_anomaly,

            "failure": failure
        }

        records.append(record)

    df = pd.DataFrame(records)

    output_path = DATA_DIR / "incidents.csv"

    df.to_csv(output_path, index=False)

    print("=" * 50)
    print("RecallOps AI - Dataset Generator")
    print("=" * 50)

    print("\nDataset generated successfully!")

    print(f"\nTotal records: {len(df)}")

    print(f"Total columns: {len(df.columns)}")

    print(f"\nSaved to: {output_path}")

    print("\nIncident Distribution:")

    print(df["incident_type"].value_counts())

    print("\nSeverity Distribution:")

    print(df["severity"].value_counts())

    print("\nAnomaly Distribution:")

    print(df["is_anomaly"].value_counts())

    print("\nMissing Values:")

    print(df.isnull().sum())

    return df


if __name__ == "__main__":

    generate_dataset(5000)