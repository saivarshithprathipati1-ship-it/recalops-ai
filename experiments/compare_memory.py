import json
import time

from backend.agents.orchestrator import process_incident


def compare_memory(error_log):

    print("=" * 60)
    print("RecallOps AI - Memory Evaluation")
    print("=" * 60)

    # Test 1: AI without Hindsight

    print("\n[1] Running AI without Hindsight...")

    start = time.perf_counter()

    without_memory = process_incident(
        error_log=error_log,
        use_memory=False
    )

    without_memory_time = round(
        time.perf_counter() - start, 2
    )

    # Test 2: AI with Hindsight

    print("\n[2] Running AI with Hindsight...")

    start = time.perf_counter()

    with_memory = process_incident(
        error_log=error_log,
        use_memory=True
    )

    with_memory_time = round(
        time.perf_counter() - start, 2
    )

    # Prepare comparison report

    comparison = {
        "without_hindsight": {
            "root_cause": without_memory[
                "probable_root_cause"
            ],
            "severity": without_memory["severity"],
            "solutions": without_memory[
                "recommended_solutions"
            ],
            "memory_count": without_memory["memory_count"],
            "response_time_seconds": without_memory_time
        },

        "with_hindsight": {
            "root_cause": with_memory[
                "probable_root_cause"
            ],
            "severity": with_memory["severity"],
            "solutions": with_memory[
                "recommended_solutions"
            ],
            "memory_count": with_memory["memory_count"],
            "response_time_seconds": with_memory_time,
            "historical_memories": with_memory[
                "historical_memories"
            ]
        }
    }

    return comparison


def evaluate_scenarios(scenarios, runner=process_incident):
    """Run a controlled A/B comparison and report observations only.

    ``scenarios`` is a list of predefined log strings. The function deliberately
    does not calculate an accuracy improvement because no ground-truth labels
    are available here.
    """
    results = []
    for name, error_log in scenarios.items():
        without = runner(error_log=error_log, use_memory=False)
        with_memory = runner(error_log=error_log, use_memory=True)
        results.append({
            "scenario": name,
            "without_hindsight": {
                "severity": without.get("severity"),
                "memory_count": without.get("memory_count", 0),
                "root_cause_present": bool(without.get("probable_root_cause")),
            },
            "with_hindsight": {
                "severity": with_memory.get("severity"),
                "memory_count": with_memory.get("memory_count", 0),
                "root_cause_present": bool(with_memory.get("probable_root_cause")),
            },
            "observed_memory_added": with_memory.get("memory_count", 0) > 0,
            "accuracy_improvement_claimed": False,
        })
    return {"scenarios": results, "ground_truth_available": False}


if __name__ == "__main__":

    sample_log = """
    ERROR: PostgreSQL connection acquisition timeout
    WARNING: Connection pool exhausted
    ERROR: Application requests failing
    WARNING: Multiple connections remain active
    """

    result = compare_memory(sample_log)

    print("\nCOMPARISON REPORT\n")

    print(json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    ))
