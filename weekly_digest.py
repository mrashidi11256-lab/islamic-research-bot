import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

MODEL = "gemini-4-hydrogen"
FREE_FALLBACK_MODELS = ("gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-4-hydrogen")
ALBAHITH_HEALTH_URL = "https://albahith-mobin.duckdns.org/api/health"
MAX_OUTPUT_TOKENS = 8192
REQUEST_TIMEOUT = 60
FREE_REQUEST_TIMEOUT = 25
MAX_RETRIES = 3
FREE_MAX_RETRIES = 1
RETRY_DELAY_SECONDS = 5
TRANSIENT_HTTP_CODES = {429, 500, 503}
LOG_FILE = "research_log.md"
SUMMARY_FILE = "WEEKLY_SUMMARY.md"
TELEGRAM_MAX_LENGTH = 4000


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
                print(f"Generated digest using {model} ({tier}).")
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


def check_albahith_health():
    try:
        req = urllib.request.Request(
            ALBAHITH_HEALTH_URL,
            headers={"User-Agent": "IslamicResearchBot-HealthCheck/1.0"},
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("status") == "ok":
            return (
                f"Al-Bahith Cloud: OK — {data.get('total_books', '?')} books / "
                f"{data.get('total_pages', '?'):,} pages"
            )
        return f"ALERT: Al-Bahith returned status={data.get('status')}"
    except Exception as e:
        return f"ALERT: Al-Bahith health check failed: {e}"


def get_recent_runs(max_runs=7):
    if not os.path.exists(LOG_FILE):
        return ""
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    parts = content.split("## Run: ")
    valid_runs = []
    for part in parts[1:]:
        stripped = part.strip()
        if not stripped:
            continue
        lines = stripped.splitlines()
        if any(line.strip().startswith("### ") for line in lines[1:]):
            valid_runs.append("## Run: " + stripped)
    return "\n\n".join(valid_runs[-max_runs:])


def split_telegram_message(text, max_len=TELEGRAM_MAX_LENGTH):
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_len:
        return [text]

    chunks = []
    remaining = text
    while len(remaining) > max_len:
        window = remaining[:max_len]
        split_at = window.rfind("\n\n")
        if split_at <= 0:
            split_at = window.rfind("\n")
        if split_at <= 0:
            split_at = window.rfind(" ")
        if split_at <= 0:
            split_at = max_len

        chunk = remaining[:split_at].rstrip()
        if chunk:
            chunks.append(chunk)
        remaining = remaining[split_at:].lstrip()

    if remaining:
        chunks.append(remaining)
    return chunks


def send_telegram(text):
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token and not chat_id:
        return
    if not token or not chat_id:
        raise ValueError("Both TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set")
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    for chunk in split_telegram_message(text):
        payload = json.dumps({"chat_id": chat_id, "text": chunk}).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
        if not resp_data.get("ok"):
            raise RuntimeError(f"Telegram API error: {resp_data}")


def main():
    recent_text = get_recent_runs(7)
    if not recent_text:
        print("No valid research_log.md entries yet.")
        return

    prompt = f"""Review the past week of automated research notes below for an AI-assisted Islamic research workflow.
Select ONLY the Top 5 to 7 most practical, non-obvious upgrades worth actually implementing.
Drop anything generic, repetitive, or low-impact.
Format as a numbered list (bold title + 2-sentence explanation). Keep under 450 words.

Notes:
{recent_text}"""

    try:
        digest = call_with_retry(prompt)
    except Exception as e:
        print(f"Gemini API error during weekly digest: {e}", file=sys.stderr)
        sys.exit(1)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"## Weekly Top Picks: {today}\n\n{digest}\n\n---\n\n"

    old = ""
    if os.path.exists(SUMMARY_FILE):
        with open(SUMMARY_FILE, "r", encoding="utf-8") as f:
            old = f.read()
    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        f.write(entry + old)

    health_line = check_albahith_health()
    print(health_line)
    try:
        send_telegram(
            f"Weekly Islamic Research Top Picks ({today})\n\n{digest}\n\n---\n{health_line}"
        )
    except Exception as e:
        print(f"Telegram delivery error: {e}", file=sys.stderr)
        sys.exit(1)

    print("Done.")


if __name__ == "__main__":
    main()
