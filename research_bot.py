import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# --- CONFIGURATION ---
MODEL = "gemini-4-hydrogen"
MAX_REQUESTS_PER_NIGHT = 6
MAX_OUTPUT_TOKENS = 8192
DELAY_SECONDS = 10
REQUEST_TIMEOUT = 60
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5
TRANSIENT_HTTP_CODES = {429, 500, 503}
LOG_FILE = "research_log.md"

TOPICS = [
    "Arabic RAG & classical text chunking (handling diacritics, footnotes vs matn, Shamela/EPUB indexing)",
    "Prompt-engineering rules to prevent fabricated volume/page numbers and fake hadith gradings",
    "Workflow design for separating Hanbali mu'tamad positions from contemporary fatwas (Ibn Baz, Ibn Uthaymeen, al-Fawzan, Permanent Committee)",
    "Hadith verification (takhrij) and verbatim Arabic quote-checking protocols for AI tools",
    "Scholarly talab al-'ilm methodology translated into concrete AI verification checks",
    "Structuring a 7-notebook NotebookLM Islamic research system (801 primary EPUB sources, Notebooks 01–06 plus Notebook 07: Refutations, Sects & Religions) for higher retrieval accuracy",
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
    api_key = os.environ["GEMINI_API_KEY"].strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is empty")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent"
    )
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": MAX_OUTPUT_TOKENS},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    candidate = data["candidates"][0]
    parts = candidate.get("content", {}).get("parts", [])
    text = "".join(
        part.get("text", "") for part in parts if not part.get("thought")
    ).strip()
    if not text:
        finish_reason = candidate.get("finishReason")
        usage = data.get("usageMetadata", {})
        raise ValueError(
            f"Empty response from {model} (finishReason={finish_reason}, usageMetadata={usage})"
        )
    return text


def call_with_retry(prompt):
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return call_gemini(MODEL, prompt)
        except urllib.error.HTTPError as e:
            last_error = e
            print(f"  {MODEL} attempt {attempt}/{MAX_RETRIES} failed: HTTP {e.code} {e.reason}")
            if e.code in TRANSIENT_HTTP_CODES and attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * attempt)
                continue
            break
        except (TimeoutError, urllib.error.URLError) as e:
            last_error = e
            print(f"  {MODEL} attempt {attempt}/{MAX_RETRIES} failed: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * attempt)
                continue
            break
        except Exception as e:
            last_error = e
            print(f"  {MODEL} attempt {attempt}/{MAX_RETRIES} failed: {e}")
            break
    raise last_error


def run_research():
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    day_offset = now.toordinal()
    findings = []
    previous_headings = get_previous_headings()
    had_error = False

    for i in range(MAX_REQUESTS_PER_NIGHT):
        topic = TOPICS[(day_offset + i) % len(TOPICS)]
        prompt = f"""
You are upgrading an AI-assisted Islamic research workflow grounded in the Qur'an, authentic Sunnah (verified via dorar.net), Athari aqeedah, classical Hanbali fiqh, and fatwas from Ibn Baz, Ibn Uthaymeen, al-Fawzan, and the Permanent Committee.

System architecture context:
- 7-notebook NotebookLM corpus (801 total primary .epub sources: NB 01: 222, NB 02: 96, NB 03: 114, NB 04: 143, NB 05: 58, NB 06: 84, NB 07: 84), including Notebook 07: "07 — Refutations, Sects & Religions" (84 EPUBs: classical & contemporary Athari refutations including Ibn Taymiyyah's al-Sarim al-Maslul & al-Tis'iniyyah, al-Harawi's Dhamm al-Kalam, al-Mu'allimi, Najdi rudud, Salih al-Fawzan, plus sects/ideologies encyclopedias).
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
            text = call_with_retry(prompt)
            findings.append(text + "\n")
            first_line = text.splitlines()[0]
            if first_line.startswith("### "):
                if previous_headings == "None yet.":
                    previous_headings = first_line
                else:
                    previous_headings += f"\n{first_line}"
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Done ({MODEL}): {first_line}")
        except Exception as e:
            print(f"[{i+1}/{MAX_REQUESTS_PER_NIGHT}] Stopped early due to error: {e}", file=sys.stderr)
            had_error = True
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
        print("No findings generated; skipping write to research_log.md.", file=sys.stderr)

    if had_error or not findings:
        print("Research run failed or produced no findings.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    run_research()
