import requests
import json
import re
from pathlib import Path
from datetime import datetime


VAULT = Path("")            # enter your path here


SOURCE_FOLDERS = [
    VAULT / "Ideas",
    VAULT / "Research",         # pulls from all of the main folders to assist in the creation of the web
    VAULT / "Projects"
]

GRAPH_FOLDER = VAULT / "GeneratedIdeas"
GRAPH_FOLDER.mkdir(exist_ok=True)

MEMORY_PATH = VAULT / "memory.json"


all_notes = []
for folder in SOURCE_FOLDERS:
    if folder.exists():                                     # gather up all of the notes
        all_notes.extend(list(folder.glob("*.md")))

if not all_notes:
    print("No notes found in Ideas, Research, or Projects.")
    exit()


if MEMORY_PATH.exists():
    memory = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))                # load memory.json (where we are storing our memory)
else:
    memory = {"notes": {}, "entities": {}, "projects": {}, "daily": {}}

print(f"🚀 Starting AI Brain Update. Found {len(all_notes)} notes.")
print("Press Ctrl+C to stop at any time.")


try:                                                                                # process notes
    for note_path in all_notes:
        today = datetime.now().strftime("%Y-%m-%d")                         # skip today's notes
        if note_path.name in memory["notes"] and memory["notes"][note_path.name]["last_processed"] == today:
            continue

        print(f"--- Processing: {note_path.stem} ---")
        content = note_path.read_text(encoding="utf-8")
        
        existing_entities = list(memory.get("entities", {}).keys())[-50:]       # link back to last 50 concepts

        prompt = f"""
You are a Knowledge Graph Architect. Build a CONNECTED web of ideas.
From the text, extract 5 concepts. 

CRITICAL: Link the concepts to each other or to existing concepts.                      
Existing library: {existing_entities}

Return ONLY 5 lines in this exact format:
[[Concept A]] -> [[Concept B]]

TEXT:
{content}
"""

        try:
            response = requests.post(
                "http://localhost:11434/api/generate",                  # call ollama
                json={
                    "model": "llama3.1:8b",
                    "prompt": prompt,
                    "stream": False
                },
                timeout=120
            )
            raw_output = response.json()["response"]
        except Exception as e:
            print(f"Ollama error on {note_path.stem}: {e}")
            continue

      
        pairs = re.findall(r"\[\[(.*?)\]\]\s*->\s*\[\[(.*?)\]\]", raw_output)

        if not pairs:
            print(f"⚠️ No connections found for {note_path.stem}")
            continue

        for source, target in pairs:
            current_content = note_path.read_text(encoding="utf-8")
            if f"[[{source}]]" not in current_content:
                with open(note_path, "a", encoding="utf-8") as f:
                    f.write(f"\n- related: [[{source}]]")

            for concept in [source, target]:
                file_path = GRAPH_FOLDER / f"{concept}.md"
                other = target if concept == source else source
                
                link_content = f"\n- [[{other}]] (related)\n- [[{note_path.stem}]] (source)\n"
                
                if not file_path.exists():
                    file_path.write_text(f"# {concept}\n\nConnections:{link_content}", encoding="utf-8")
                else:
                    existing_text = file_path.read_text(encoding="utf-8")
                    if f"[[{other}]]" not in existing_text:
                        file_path.write_text(existing_text + link_content, encoding="utf-8")

                memory["entities"].setdefault(concept, [])
                if note_path.name not in memory["entities"][concept]:
                    memory["entities"][concept].append(note_path.name)

        memory["notes"][note_path.name] = {"last_processed": today}
        print(f"✅ Linked {len(pairs)} concept pairs.")

except KeyboardInterrupt:
    print("\n\n🛑 Interrupt detected. Saving progress...")

finally:
    MEMORY_PATH.write_text(json.dumps(memory, indent=2), encoding="utf-8")      # save memory
    print("💾 Memory saved. Brain update complete.")
