import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# --- CONFIGURATION ---
MODEL = "gemini-4-hydrogen"
FREE_FALLBACK_MODELS = ("gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-4-hydrogen")
MAX_REQUESTS_PER_NIGHT = 6
MAX_OUTPUT_TOKENS = 8192
DELAY_SECONDS = 10
REQUEST_TIMEOUT = 60
FREE_REQUEST_TIMEOUT = 25
MAX_RETRIES = 3
FREE_MAX_RETRIES = 1
RETRY_DELAY_SECONDS = 5
TRANSIENT_HTTP_CODES = {429, 500, 503}
LOG_FILE = "research_log.md"

TOPICS = [
    "Arabic SQLite FTS5 & hybrid retrieval tuning for classical Islamic texts (morphological/root query expansion, diacritic/hamza/ta-marbuta normalization, BM25 field weighting, and reranking across Al-Bahith's 660 whole books / 1.15M pages (and NotebookLM's 860 EPUBs), including dense 1-line rijal dictionaries like Taqrib al-Tahdhib and Arabic lexicons where vector search misses short entries)",
    "Multi-turn Islamic research conversation memory & follow-up grounding (reusing prior verified passages without losing citation provenance, handling topic shifts, and preventing cross-turn drift in a FastAPI + SQLite chat app)",
    "Auditing screenshots, social media clips, and pasted Arabic/English claims via vision-to-RAG verification (OCR error recovery, detecting cropped/out-of-context quotes, and tracing claimed book citations back to primary Shamela pages)",
    "Cross-domain Isnād & Rijal verification linking NB 02 (Hadith Texts, Takhrij & 'Ilal) and NB 03 (Hadith Shuruh) with NB 10 (Rijal & Jarh wa Ta'dil: Tahdhib al-Kamal, Taqrib al-Tahdhib, Mizan al-I'tidal, al-Jarh wal-Ta'dil) and automated dorar.net takhrij workflows without conflating chain vs. matn defects ('ilal/shudhūdh)",
    "Tracing classical Hanbali madhhab layers accurately in retrieval and synthesis (distinguishing Imam Ahmad's Masa'il narrations, Ibn Qudamah's comparative fiqh, al-Mardawi's al-Insaf, late mu'tamad in al-Iqna'/al-Muntaha/Daqa'iq/Matalib, and Ibn Taymiyyah's ikhtiyarat, and contrasting NB 05 Hanbali mu'tamad against NB 06 Salaf Fiqh & Early Madhahib via the 00 anchor indices)",
    "Automated evaluation harnesses, golden regression tests, and failure telemetry for an Islamic RAG engine (measuring citation fidelity, verbatim quote accuracy, Hanbali mu'tamad drift, and retrieval recall across all 11 domains (8 Active + 3 Reference))",
    "Advanced Athari refutation (al-radd) retrieval and argument-auditing edge cases across NB 08 (Refutations, Sects & Religions) and NB 01–07/09–11 (cross-checking sect encyclopedias against primary classical rudud, verifying opponent attributions, and balancing academic fairness without strawmanning)",
    "High-precision Usul al-Fiqh, Qawa'id Fiqhiyyah, and Tafsir bil-Ma'thur synthesis in RAG (resolving apparent textual conflicts via jam'/tarjih/naskh, distinguishing Sahabi/Tabi'i athar chains, and preserving scholarly caveats under token budgets)",
]


def get_previous_headings():
    if not os.path.exists(LOG_FILE):
        return "None yet."
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        headings = [line.strip() for line in f if line.startswith("### ")]
    return "\n".join(headings) if headings else "None yet."


def call_gemini(model, prompt, api_key=None, timeout=REQUEST_TIMEOUT):
    key = (api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        raise ValueError("API key is empty")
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
            "x-goog-api-key": key,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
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
    primary_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    free_key = (os.environ.get("GEMINI_FREE_API_KEY") or "").strip()
    candidates = []
    if primary_key:
        candidates.append((MODEL, primary_key, "paid"))
    if free_key:
        for fm in FREE_FALLBACK_MODELS:
            candidates.append((fm, free_key, "free"))
    if not candidates:
        raise ValueError("Neither GEMINI_API_KEY nor GEMINI_FREE_API_KEY is set")

    last_error = None
    for model, key, tier in candidates:
        retries = FREE_MAX_RETRIES if tier == "free" else MAX_RETRIES
        req_timeout = FREE_REQUEST_TIMEOUT if tier == "free" else REQUEST_TIMEOUT
        for attempt in range(1, retries + 1):
            try:
                text = call_gemini(model, prompt, api_key=key, timeout=req_timeout)
                if tier == "free":
                    print(f"  (Used free-tier fallback: {model})")
                return text
            except urllib.error.HTTPError as e:
                last_error = e
                print(f"  [{tier}] {model} attempt {attempt}/{retries} failed: HTTP {e.code} {e.reason}")
                if e.code == 429 and free_key and tier == "paid":
                    print("  Paid key hit HTTP 429 / cap — switching to GEMINI_FREE_API_KEY fallback.")
                    break
                if e.code in TRANSIENT_HTTP_CODES and attempt < retries:
                    time.sleep(RETRY_DELAY_SECONDS * attempt)
                    continue
                break
            except (TimeoutError, urllib.error.URLError) as e:
                last_error = e
                print(f"  [{tier}] {model} attempt {attempt}/{retries} failed: {e}")
                if attempt < retries:
                    time.sleep(RETRY_DELAY_SECONDS * attempt)
                    continue
                break
            except Exception as e:
                last_error = e
                print(f"  [{tier}] {model} attempt {attempt}/{retries} failed: {e}")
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
- Primary engine ("Al-Bahith"): custom FastAPI web app + 24/7 Oracle Cloud VPS + iPhone PWA backed by SQLite WAL + FTS5 indexing 659 whole primary Shamela/official books (1,137,507 pages; 'Umdat al-Qari retired; al-Tabarani's 3 Mu'jams promoted to T1_PRIMARY) across 8 shelves (01 Hadith & Tafsir: 122, 02 Aqeedah & Manhaj: 122, 03 Hanbali Fiqh & Usul: 85, 04 Fatwas: 25, 05 Contemporary Ulama & Transcripts: 147, 06 Sirah, Tarikh & Biographies: 40, 07 Refutations, Sects & Religions: 89, 08 Salaf Fiqh & Early Madhahib: 29), with multi-turn SQLite chat history, screenshot/photo claim upload, Single-Pass Fast Path (gemini-3-flash-preview for basic & Free-Tier fallback), Smart Web Grounding (Google Search off when local hits suffice), and Paid Tier 1 Gemini API (gemini-3.5-flash-lite planner + gemini-4-hydrogen deep research/radd).
- Cloud backup: 11-notebook NotebookLM (8 Active + 3 Reference, 860 sources: NB 01 Qur'an & Tafsir: 60 [100% Athari], NB 02 Hadith Texts/Takhrij/'Ilal: 127, NB 03 Hadith Shuruh/Ahkam/Adab: 69, NB 04 Aqeedah/Tawhid/Manhaj: 124, NB 05 Hanbali Fiqh & Usul: 119, NB 06 Salaf Fiqh & Early Madhahib: 58, NB 07 Contemporary Fatwas & Nawazil: 85, NB 08 Refutations/Sects/Religions: 95; Reference NB 09 Sirah/Tarikh/Tabaqat: 60, NB 10 Rijal & Jarh wa Ta'dil: 44, NB 11 Arabic Lexicons & Grammar: 19), governed by active v5.4 skills (basic-islam, advanced-islam, radd-islam; 36 approved contemporary scholars). Note mapping difference: Al-Bahith uses 8 shelves (08 = Salaf Fiqh, 07 = Refutations) while NotebookLM uses 11 notebooks (06 = Salaf Fiqh, 08 = Refutations, 10 = Rijal).
- Already implemented in Al-Bahith & skills (DO NOT re-suggest): separate text_verbatim vs. hamesh_verbatim footnote storage; typed [RAW_LOCATOR] headers (VOL_PAGE / ATHAR_SEQ / LESSON_EPISODE) with pagination labels; isolated dual-lane Hanbali retrieval (MUTAMAD_LANE including Matalib Uli al-Nuha, excluding al-Sharh al-Mumti' & Zad vs. CONTEMPORARY_LANE fatwas); interleaved [MATN: (...)] commentary span annotation; deterministic post-generation verifier (verifier.py + hadith_diff.py) checking [S#] IDs, read_book_page extra_texts, verbatim Arabic quotes, barred domains, and clause-level ziyadah/anti-talfiq diffs; FTS5 NEAR() stopword + بن/ابن patronymic proximity matching for Taqrib al-Tahdhib; Single-Pass Fast Path (~2s TTFT) + Smart Web Grounding + fast Free-Tier fallback chain (3-flash → 3.5-lite → 3.1-lite → 4-hydrogen); NB 07/08 dialectical framing tags (MANTUQ / LAZIM / FA_IN_QILA / JAWAB) + +/-1 page context hydration for istidrak pivots; istifsal before takfir; isnad-vs-matn verdict separation; ihtijaj vs. ilzam evidence-role tagging; never-clip trailing grading exceptions (دون قوله...); 11-notebook 8 Active + 3 Reference split with 00 hierarchy/index anchor files (NB 05 & NB 06), cached single-file anchor source_names, hard ban on list_notebooks, per-turn & same-notebook call budgets, and NB 10/11 narrow-identifier rules.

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
