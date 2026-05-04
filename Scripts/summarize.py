import requests
from pathlib import Path

VAULT = Path("/Users/evelyn/Documents/AI Second Brain")

INPUT = VAULT / "Inbox" / "test-note.md"
OUTPUT = VAULT / "Ideas" / "summary-test-note.md"

note = INPUT.read_text(encoding="utf-8")

prompt = f"""
Summarize this into:
- Brief Summary
- Interesting ideas about the subject
- Possible resources to explore more
- Action items

{note}
"""

response = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "llama3.1:8b",
        "prompt": prompt,
        "stream": False
    }
)

result = response.json()["response"]

OUTPUT.write_text(result, encoding="utf-8")

print("Task complete: the summary has been created")
