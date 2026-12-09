import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# --- CONFIGURATION ---
MODELS = ["gemini-3.8-flash", "gemini-4-hydrogen"]  # Primary + automatic fallback
MAX_REQUESTS_PER_NIGHT = 6
DELAY_SECONDS = 10
REQUEST_TIMEOUT = 60
RETRY_DELAY_SECONDS = 5
TRANSIENT_HTTP_CODES = {429, 503}
LOG_FILE = "research_log.md"

TOPICS = [
    "Arabic RAG & classical text chunking (handling diacritics, footnotes vs matn, Shamela/EPUB indexing)",
    "Prompt-engineering rules to prevent fabricated volume/page numbers and fake hadith gradings",
    "Workflow design for separating Hanbali mu'tamad positions from contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee)",
    "Hadith verification (takhrij) and verbatim Arabic quote-checking protocols for AI tools",
    "Scholarly talab al-'ilm methodology translated into concrete AI verification checks",
    "Structuring a 7-notebook NotebookLM Islamic research system (554 primary EPUB sources, Notebooks 01–06 plus Notebook 07: Refutations, Sects & Religions) for higher retrieval accuracy",
    "Auditing opponent quotes, hadith citations, and non-Muslim scripture references in RAG/NotebookLM refutations without hallucination or strawmanning (radd-islam workflow)",
    "Enforcing istifṣāl (clarifying ambiguous terms before ruling) and preserving academic-specialist caveats when cross-referencing Notebook 07 against primary creed/hadith notebooks (01–06)",
]


def get_previous_headings():
    if not os.path.exists(LOG_FILE):
        return "None yet."
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        headings = [line.strip() for line in f if line.startswith("### ")]
    return "\n".join(headings[-40:]) if headings else "None yet."


def call_gemini(model, prompt):
    api_key = os.environ["GEMINI_API_KEY"]
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    parts = data["candidates"][0]["content"]["parts"]
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise ValueError(f"Empty response from {model}")
    return text


def call_with_fallback(prompt):
    last_error = None
    for model in MODELS:
        for attempt in range(2):
            try:
                return call_gemini(model, prompt), model
            except urllib.error.HTTPError as e:
                last_error = e
                print(f"  {model} attempt {attempt + 1} failed: HTTP {e.code} {e.reason}")
                if e.code in TRANSIENT_HTTP_CODES and attempt == 0:
                    time.sleep(RETRY_DELAY_SECONDS)
                    continue
                break
            except (TimeoutError, urllib.error.URLError) as e:
                last_error = e
                print(f"  {model} attempt {attempt + 1} failed: {e}")
                if attempt == 0:
                    time.sleep(RETRY_DELAY_SECONDS)
                    continue
                break
            except Exception as e:
                last_error = e
                print(f"  {model} attempt {attempt + 1} failed: {e}")
                break
    raise last_error


def run_research():
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    day_offset = now.toordinal()
    findings = []
    previous_headings = get_previous_headings()

    for i in range(MAX_REQUESTS_PER_NIGHT):
        topic = TOPICS[(day_offset + i) % len(TOPICS)]
        prompt = f"""
You are upgrading an AI-assisted Islamic research workflow grounded in the Qur'an, authentic Sunnah (verified via dorar.net), Athari aqeedah, classical Hanbali fiqh, and fatwas from Ibn Baz, Ibn Uthaymeen, al-Fawzan, and the Permanent Committee.

System architecture context:
- 7-notebook NotebookLM corpus (554 total primary .epub sources), including Notebook 07: "07 — Refutations, Sects & Religions" (63 EPUBs / 49 vetted classical & contemporary Athari refutation works covering Christianity, Judaism, Shi'a/Rafidah, Hadith rejectors, Jahmiyyah, Mu'tazilah, Ash'aris, Khawarij/Ibadiyyah, Sufism/grave-worship, Batiniyyah, Qadariyyah, plus sects/ideologies encyclopedias).
- Active skills: basic-islam, advanced-islam, and radd-islam (strict Athari/Hanbali zero-improvisation retrieval).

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
            if not text:
                print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Empty response from {used_model}; skipping.")
                continue
            findings.append(text + "\n")
            first_line = text.splitlines()[0]
            if first_line.startswith("### "):
                if previous_headings == "None yet.":
                    previous_headings = first_line
                else:
                    previous_headings += f"\n{first_line}"
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Done ({used_model}): {first_line}")
        except Exception as e:
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Stopped early: {e}")
            break

        if i < MAX_REQUESTS_PER_NIGHT - 1:
            time.sleep(DELAY_SECONDS)

    if findings:
        prefix = ""
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 0:
            prefix = "\n"
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{prefix}## Run: {today}\n\n" + "\n".join(findings))
    else:
        print("No findings generated; skipping write to research_log.md.")


if __name__ == "__main__":
    run_research()
