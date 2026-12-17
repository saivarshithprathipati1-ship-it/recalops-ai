from experiments.compare_memory import evaluate_scenarios


def test_memory_comparison_reports_observations_without_claiming_accuracy():
    def runner(error_log, use_memory):
        return {
            "severity": "High",
            "probable_root_cause": "pool exhaustion",
            "memory_count": 1 if use_memory else 0,
        }

    report = evaluate_scenarios({"database": "connection timeout"}, runner)
    assert report["ground_truth_available"] is False
    assert report["scenarios"][0]["observed_memory_added"] is True
    assert report["scenarios"][0]["accuracy_improvement_claimed"] is False
