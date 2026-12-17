"""Full synthetic API workflow. Demo by default; cloud writes require explicit consent.
For cloud, configure a dedicated test database/project and Hindsight bank in .env.
The relational incident is deleted on exit; historical memory survives deletion.
"""
import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cloud", action="store_true", help="Test the configured live providers.")
    parser.add_argument("--confirm-test-resources", action="store_true", help="Confirm database and memory bank are dedicated test resources; synthetic memory will remain.")
    args = parser.parse_args()
    load_dotenv(Path(__file__).with_name(".env"))
    if args.cloud:
        if not args.confirm_test_resources or os.getenv("RECALLOPS_MODE") != "cloud":
            parser.error("Cloud requires RECALLOPS_MODE=cloud and --confirm-test-resources.")
        if not os.getenv("FEEDBACK_VERIFICATION_TOKEN") or not os.getenv("TELEMETRY_AUTH_TOKEN"):
            parser.error("Configure both private verification tokens in .env.")
    else:
        import tempfile
        temp = tempfile.TemporaryDirectory(prefix="recallops-verify-")
        os.environ.update(RECALLOPS_MODE="demo", RECALLOPS_LOCAL_DB=str(Path(temp.name)/"test.db"), TELEMETRY_DB_PATH=str(Path(temp.name)/"telemetry.db"), FEEDBACK_VERIFICATION_TOKEN="synthetic-verification", TELEMETRY_AUTH_TOKEN="synthetic-telemetry")
    from backend.app import create_app
    from backend.database import engine
    client = create_app().test_client()
    verification = {"X-Verification-Token": os.environ["FEEDBACK_VERIFICATION_TOKEN"]}
    telemetry = {"X-Telemetry-Token": os.environ["TELEMETRY_AUTH_TOKEN"]}
    def call(method, path, status=200, **kwargs):
        response = client.open(path, method=method, **kwargs)
        if response.status_code != status:
            raise RuntimeError(f"{method} {path} returned {response.status_code}, expected {status}")
        return response.get_json()
    path = None
    marker = "Synthetic RecallOPS verification " + uuid4().hex[:10]
    log = marker + ": PostgreSQL connection pool exhausted; synthetic timeout."
    try:
        health = call("GET", "/api/health")
        if health["mode"] != ("cloud" if args.cloud else "demo"):
            raise RuntimeError("Unexpected runtime mode")
        print("Database health: PASS")
        tables = call("GET", "/api/database/tables")["tables"]
        if not {"incidents","incident_logs","predictions","resolutions","learning_records","users"}.issubset(tables):
            raise RuntimeError("Required tables missing: initialize schema first")
        created = call("POST", "/api/incidents/",201,json={"title":marker,"description":log,"severity":"high","service_name":"PostgreSQL"})
        path="/api/incidents/"+created["incident"]["id"]
        call("POST",path+"/logs",201,json={"log_message":log,"log_level":"ERROR"})
        print("Create incident and log: PASS")
        now = datetime.now(timezone.utc).replace(second=0,microsecond=0)
        # These numbers are an explicitly synthetic fixture, never live telemetry.
        history=[{"timestamp":(now+timedelta(minutes=i-9)).isoformat(),"cpu_usage":40+i*5,"memory_usage":45+i*4,"disk_usage":50,"network_latency":40+i*10,"error_rate":1+i*2,"response_time":300+i*300,"active_connections":40+i*30,"request_count":500} for i in range(10)]
        report=call("POST",path+"/analyze",201,json={"error_log":log,"metrics":history[-1],"metrics_history":history,"use_memory":True,"ongoing_failure":False})["analysis"]
        print("Module statuses:",report["module_status"])
        if not all(status=="success" for status in report["module_status"].values()):
            raise RuntimeError("Not all analysis modules succeeded")
        if call("GET",path+"/predictions")["total_predictions"] != 1:
            raise RuntimeError("Prediction was not stored")
        print("ML inference, AI investigation and prediction storage: PASS")
        resolved=call("POST",path+"/resolutions",201,json={"root_cause":"Synthetic connection leak "+marker,"resolution_steps":"Synthetic test: close connections after use","verified":True},headers=verification)
        learn=path+"/resolutions/"+resolved["resolution"]["id"]+"/learn"
        feedback={"successful":True,"engineer_notes":marker,"synthetic":True}
        first=call("POST",learn,json=feedback,headers=verification)
        if first.get("duplicate") is not False:
            raise RuntimeError("Unexpected duplicate")
        if call("POST",learn,json=feedback,headers=verification).get("duplicate") is not True:
            raise RuntimeError("Duplicate learning was not prevented")
        print("Verified memory retention and idempotency: PASS")
        from urllib.parse import urlencode
        import time
        for attempt in range(5):
            recalled=call("GET","/api/memory/search?"+urlencode({"q":marker+" PostgreSQL connection leak"}),headers=telemetry)
            if any(marker.lower() in item.lower() for item in recalled["memories"]):
                print("Recall of synthetic marker: PASS")
                break
            if attempt < 4:
                time.sleep(2)
        else:
            raise RuntimeError("Retain succeeded, but unique marker was not retrieved; inspect Hindsight indexing/memory.")
        call("PUT",path,json={"status":"resolved"})
        if call("GET",path)["incident"]["status"]!="resolved":
            raise RuntimeError("Update not persisted")
        print("Incident status update: PASS")
        print("Synthetic end-to-end workflow: PASS")
        return 0
    except Exception as exc:
        print("Workflow FAILED:",type(exc).__name__,str(exc))
        return 1
    finally:
        if path:
            result=client.delete(path)
            print("Synthetic relational record cleanup:", "PASS" if result.status_code==200 else "FAILED; remove the test incident manually")
        engine.dispose()
        if not args.cloud:
            temp.cleanup()
        elif path:
            print("Synthetic retained memory is historical and remains in the dedicated test bank.")
if __name__=="__main__":
    raise SystemExit(main())
