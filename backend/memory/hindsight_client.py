import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

BANK_ID = os.getenv("HINDSIGHT_BANK_ID", "recallops")

def local_mode():
    return os.getenv("RECALLOPS_MODE", "demo").lower() == "demo"


def get_client():

    return Hindsight(
        base_url=os.environ["HINDSIGHT_API_URL"],
        api_key=os.environ["HINDSIGHT_API_KEY"],
        timeout=60.0, max_attempts=1
    )


def retain_incident(incident_id, content):
    if local_mode():
        from backend.memory.local_store import retain
        return retain(incident_id, content)

    with get_client() as client:

        response = client.retain(
            bank_id=BANK_ID,
            content=content,
            document_id=incident_id,
            retain_async=False
        )
        if response.success is not True:
            raise RuntimeError("Hindsight did not confirm retention.")

    return True


def recall_incidents(query):
    if local_mode():
        from backend.memory.local_store import recall
        return recall(query)

    with get_client() as client:

        response = client.recall(
            bank_id=BANK_ID,
            query=query,
            max_tokens=2048
        )

        memories = [
            memory.text
            for memory in response.results
        ]

    return memories


def reflect_incidents(query):
    if local_mode():
        return "\n\n".join(recall_incidents(query)) or "No matching local demo memories."

    with get_client() as client:

        response = client.reflect(
            bank_id=BANK_ID,
            query=query
        )

    return response.text


if __name__ == "__main__":

    print("Searching Hindsight memories...")

    memories = recall_incidents(
        "PostgreSQL connection timeout and pool exhaustion"
    )

    print(f"\nMemories retrieved: {len(memories)}")

    for index, memory in enumerate(memories, start=1):

        print(f"\nMemory {index}:")
        print(memory)