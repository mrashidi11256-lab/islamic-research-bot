import os
import time
from datetime import datetime, timezone
from google import genai

# --- CONFIGURATION ---
MODELS = ["gemini-4-hydrogen", "gemini-3.8-flash"]  # Primary + automatic fallback
MAX_REQUESTS_PER_NIGHT = 6
DELAY_SECONDS = 15
LOG_FILE = "research_log.md"
USE_GOOGLE_SEARCH = False

TOPICS = [
    "Arabic RAG & classical text chunking (handling diacritics, footnotes vs matn, Shamela/EPUB indexing)",
    "Prompt-engineering rules to prevent fabricated volume/page numbers and fake hadith gradings",
    "Workflow design for separating Hanbali mu'tamad positions from contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee)",
    "Hadith verification (takhrij) and verbatim Arabic quote-checking protocols for AI tools",
    "Scholarly talab al-'ilm methodology translated into concrete AI verification checks",
    "Structuring a 6-notebook NotebookLM Islamic research system for higher retrieval accuracy",
]

client = genai.Client()

def get_previous_headings():
    if not os.path.exists(LOG_FILE):
        return "None yet."
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        headings = [line.strip() for line in f if line.startswith("### ")]
    return "\n".join(headings[-40:]) if headings else "None yet."

def call_with_fallback(prompt):
    last_error = None
    for model in MODELS:
        for attempt in range(2):
            kwargs = {"model": model, "input": prompt}
            if USE_GOOGLE_SEARCH:
                kwargs["tools"] = [{"type": "google_search"}]
            try:
                interaction = client.interactions.create(**kwargs)
                return interaction.output_text.strip(), model
            except Exception as e:
                last_error = e
                print(f"  {model} attempt {attempt + 1} failed: {e}")
                time.sleep(10 * (attempt + 1))
    raise last_error

def run_research():
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    findings = []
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
        try:
            text, used_model = call_with_fallback(prompt)
            findings.append(text + "\n")
            first_line = text.splitlines()[0] if text else ""
            if first_line.startswith("### "):
                previous_headings += f"\n{first_line}"
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Done ({used_model}): {first_line}")
        except Exception as e:
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Stopped early: {e}")
            break

        if i < MAX_REQUESTS_PER_NIGHT - 1:
            time.sleep(DELAY_SECONDS)

    if findings:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n## Run: {today}\n\n" + "\n".join(findings))
    else:
        print("No findings generated; skipping write to research_log.md.")

if __name__ == "__main__":
    run_research()
