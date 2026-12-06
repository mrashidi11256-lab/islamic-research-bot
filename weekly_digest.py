import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

MODELS = ["gemini-3.8-flash", "gemini-4-hydrogen"]
REQUEST_TIMEOUT = 60
RETRY_DELAY_SECONDS = 5
TRANSIENT_HTTP_CODES = {429, 503}
LOG_FILE = "research_log.md"
SUMMARY_FILE = "WEEKLY_SUMMARY.md"
TELEGRAM_MAX_LENGTH = 4000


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
                text = call_gemini(model, prompt)
                print(f"Generated digest using {model}.")
                return text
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
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    for chunk in split_telegram_message(text):
        payload = json.dumps({"chat_id": chat_id, "text": chunk}).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=15):
            pass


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

    digest = call_with_fallback(prompt)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"## Weekly Top Picks: {today}\n\n{digest}\n\n---\n\n"

    old = ""
    if os.path.exists(SUMMARY_FILE):
        with open(SUMMARY_FILE, "r", encoding="utf-8") as f:
            old = f.read()
    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        f.write(entry + old)

    send_telegram(f"Weekly Islamic Research Top Picks ({today})\n\n{digest}")
    print("Done.")


if __name__ == "__main__":
    main()
