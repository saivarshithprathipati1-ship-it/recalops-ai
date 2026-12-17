"""Read-only provider preflight. Diagnostic query is synthetic; no memory is written."""
import os
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(Path(__file__).resolve().parent / ".env")

def main():
    if os.getenv("RECALLOPS_MODE") != "cloud":
        print("Set RECALLOPS_MODE=cloud in .env before checking live providers.")
        return 1
    checks = []
    def db():
        from backend.database import test_database_connection
        test_database_connection()
    def groq():
        from backend.agents.incident_agent import analyze_incident
        analyze_incident("Synthetic connectivity check: database connection timeout.")
    def memory():
        from backend.memory.hindsight_client import recall_incidents
        recall_incidents("Synthetic connectivity check")
    for name, function in [("PostgreSQL",db),("Groq",groq),("Hindsight recall",memory)]:
        try:
            function()
            print(name + ": PASS")
            checks.append(True)
        except Exception as exc:
            print(name + ": FAILED (" + type(exc).__name__ + "). Check credentials, permissions, and network.")
            checks.append(False)
    return 0 if all(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
