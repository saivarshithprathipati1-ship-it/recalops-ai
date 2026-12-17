import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.environ["GROQ_API_KEY"]
)

model = os.environ["GROQ_MODEL"]

error_log = """
ERROR: PostgreSQL connection timeout
WARNING: Connection pool limit exceeded
ERROR: Unable to establish database connection
"""

response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "system",
            "content": (
                "You are an expert DevOps incident response agent. "
                "Analyse error logs, identify probable root causes "
                "and recommend safe troubleshooting steps."
            )
        },
        {
            "role": "user",
            "content": f"Analyse these error logs:\n{error_log}"
        }
    ],
    temperature=0.2,
    max_completion_tokens=2048
)

print("Groq AI connected successfully!")

print("\nIncident Analysis:\n")

print(response.choices[0].message.content)