import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

api_key = os.environ["HINDSIGHT_API_KEY"]
base_url = os.environ["HINDSIGHT_API_URL"]
bank_id = os.environ["HINDSIGHT_BANK_ID"]

with Hindsight(
    base_url=base_url,
    api_key=api_key
) as client:

    # Store a synthetic historical incident
    client.retain(
        bank_id=bank_id,
        content=(
            "Incident INC-001: PostgreSQL connection "
            "timeouts were caused by connection pool exhaustion. "
            "The engineer verified that correcting the "
            "connection pool configuration resolved the issue."
        ),
        document_id="synthetic-incident-001"
    )

    print("Incident stored successfully.")

    # Retrieve relevant memories
    result = client.recall(
        bank_id=bank_id,
        query="What caused PostgreSQL connection timeouts?"
    )

    print("\nRecalled memories:")

    for memory in result.results:
        print(memory.text)

    # Generate a memory-based answer
    answer = client.reflect(
        bank_id=bank_id,
        query="How was the previous database issue resolved?"
    )

    print("\nHindsight reflection:")
    print(answer.text)