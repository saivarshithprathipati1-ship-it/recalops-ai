import json

from backend.agents.incident_agent import analyze_incident
from backend.memory.hindsight_client import recall_incidents


def process_incident(error_log, use_memory=True):

    if not isinstance(error_log, str) or not error_log.strip():
        raise ValueError("Incident logs cannot be empty.")

    memories = []

    # Step 1: Retrieve historical incidents
    if use_memory:
        memories = recall_incidents(error_log)

        # Remove exact duplicate memories
        memories = list(dict.fromkeys(memories))

    # Step 2: Generate AI analysis
    analysis = analyze_incident(
        error_log=error_log,
        memories=memories
    )

    # Step 3: Attach memory information
    analysis["memory_enabled"] = use_memory
    analysis["memory_count"] = len(memories)
    analysis["memory_context_provided"] = bool(memories)
    analysis["historical_memories"] = memories
    analysis["requires_human_review"] = True

    return analysis


if __name__ == "__main__":

    sample_log = """
    ERROR: PostgreSQL connection timeout
    WARNING: Connection pool exhausted
    ERROR: Application unable to connect to database
    """

    print("RecallOps AI — Incident Response Engine")
    print("=" * 50)

    print("\nAnalyzing incident with Hindsight memory...\n")

    result = process_incident(
        error_log=sample_log,
        use_memory=True
    )

    print(json.dumps(result, indent=4, ensure_ascii=False))