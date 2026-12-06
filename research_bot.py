import os
import time
from datetime import datetime
from google import genai

# --- CONFIGURATION ---
MODEL = "gemini-4-hydrogen"   # Fast, capable model (or "gemini-3.8-flash")
MAX_REQUESTS_PER_NIGHT = 6    # Hard cap per nightly run
DELAY_SECONDS = 15            # Pause between requests to stay under RPM limits
LOG_FILE = "research_log.md"
USE_GOOGLE_SEARCH = False     # Set True only if billing is enabled on your API key

TOPICS = [
    "Arabic RAG & classical text chunking (handling diacritics, footnotes vs matn, Shamela/EPUB indexing)",
    "Prompt-engineering rules to prevent fabricated volume/page numbers and fake hadith gradings",
    "Workflow design for separating Hanbali mu'tamad positions from contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee)",
    "Hadith verification (takhrij) and verbatim Arabic quote-checking protocols for AI tools",
    "Scholarly talab al-'ilm methodology translated into concrete AI verification checks",
    "Structuring a 6-notebook NotebookLM Islamic research system for higher retrieval accuracy",
]

client = genai.Client()  # Automatically reads GEMINI_API_KEY from environment

def get_previous_headings():
    if not os.path.exists(LOG_FILE):
        return "None yet."
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        headings = [line.strip() for line in f if line.startswith("### ")]
    # Pass the last 40 findings so Gemini doesn't repeat them
    return "\n".join(headings[-40:]) if headings else "None yet."

def run_research():
    today = datetime.utcnow().strftime("%Y-%m-%d")
    new_entries = [f"\n## Run: {today}\n"]
    previous_headings = get_previous_headings()

    for i in range(MAX_REQUESTS_PER_NIGHT):
        topic = TOPICS[i % len(TOPICS)]
        prompt = f"""
You are upgrading an AI-assisted Islamic research workflow grounded in the Qur'an, authentic Sunnah (verified via dorar.net), Athari aqeedah, classical Hanbali fiqh, and fatwas from Ibn Baz, Ibn Uthaymeen, al-Fawzan, and the Permanent Committee.

Topic for this run: {topic}

Already covered (DO NOT repeat these):
{previous_headings}

Task:
Provide 1 concrete, non-obvious improvement, prompt rule, or technical method.
- Start with a short title on the first line formatted as: ### [Short Specific Title]
- Explain the exact technique or copy-paste rule.
- Explain what failure mode it prevents.
- Never invent quotes, hadith numbers, or page numbers.
- Keep it under 200 words.
"""
        kwargs = {"model": MODEL, "input": prompt}
        if USE_GOOGLE_SEARCH:
            kwargs["tools"] = [{"type": "google_search"}]

        try:
            interaction = client.interactions.create(**kwargs)
            text = interaction.output_text.strip()
            new_entries.append(text + "\n")
            # Update in-memory list so later iterations tonight don't repeat each other
            first_line = text.splitlines()[0] if text else ""
            if first_line.startswith("### "):
                previous_headings += f"\n{first_line}"
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Done: {first_line}")
        except Exception as e:
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Stopped early due to error: {e}")
            break

        if i < MAX_REQUESTS_PER_NIGHT - 1:
            time.sleep(DELAY_SECONDS)

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write("\n".join(new_entries))

if __name__ == "__main__":
    run_research()
