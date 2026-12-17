import os
import sys
import json
import threading

from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from dotenv import load_dotenv


load_dotenv()

BASE_URL = "http://127.0.0.1:5000"

INCIDENT_ID = "9e738da9-482b-47d3-8d09-66fe6c05c264"

TOKEN = os.getenv("FEEDBACK_VERIFICATION_TOKEN")

TOTAL_REQUESTS = 5

barrier = threading.Barrier(TOTAL_REQUESTS)


def send_request(request_number, resolution_id):

    url = (
        f"{BASE_URL}/api/incidents/{INCIDENT_ID}"
        f"/resolutions/{resolution_id}/learn"
    )

    payload = {
        "successful": True,
        "engineer_notes": "Synthetic concurrency test",
        "synthetic": True
    }

    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Verification-Token": TOKEN
        },
        method="POST"
    )

    barrier.wait(timeout=15)

    try:

        with urlopen(request, timeout=120) as response:

            result = json.loads(response.read())

            return {
                "request": request_number,
                "http_status": response.status,
                "duplicate": result.get("duplicate"),
                "learning_status": result.get(
                    "learning_status"
                )
            }

    except HTTPError as error:

        result = json.loads(error.read())

        return {
            "request": request_number,
            "http_status": error.code,
            "learning_status": result.get(
                "learning_status"
            )
        }

    except Exception as error:

        return {
            "request": request_number,
            "error": type(error).__name__
        }


def run_test(resolution_id):

    print("=" * 55)
    print("RecallOPS AI - Concurrent Learning Test")
    print("=" * 55)

    with ThreadPoolExecutor(
        max_workers=TOTAL_REQUESTS
    ) as executor:

        futures = [
            executor.submit(
                send_request,
                number,
                resolution_id
            )
            for number in range(1, TOTAL_REQUESTS + 1)
        ]

        results = [
            future.result()
            for future in futures
        ]

    for result in results:
        print(json.dumps(result, indent=2))

    new_learning = sum(
        result.get("http_status") == 200
        and result.get("duplicate") is False
        for result in results
    )

    duplicates = sum(
        result.get("http_status") == 200
        and result.get("duplicate") is True
        for result in results
    )

    blocked = sum(
        result.get("http_status") == 409
        and result.get("learning_status") == "processing"
        for result in results
    )

    print("\n" + "=" * 55)
    print("TEST SUMMARY")
    print("=" * 55)

    print("Total requests:", TOTAL_REQUESTS)
    print("New learning operations:", new_learning)
    print("Duplicate responses:", duplicates)
    print("Concurrent requests blocked:", blocked)

    passed = (
        new_learning == 1
        and new_learning + duplicates + blocked
        == TOTAL_REQUESTS
    )

    if passed:
        print("\nCONCURRENCY TEST PASSED")
    else:
        print("\nCONCURRENCY TEST FAILED")

    return passed


if __name__ == "__main__":

    if not TOKEN:
        raise RuntimeError(
            "Verification token is missing."
        )

    if len(sys.argv) != 2:
        raise SystemExit(
            "Provide a fresh resolution ID."
        )

    success = run_test(sys.argv[1])

    sys.exit(0 if success else 1)