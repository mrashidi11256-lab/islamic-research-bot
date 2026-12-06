import json
import os
import urllib.request
from datetime import datetime, timezone

MODEL = "gemini-3.8-flash"
LOG_FILE = "research_log.md"
SUMMARY_FILE = "WEEKLY_SUMMARY.md"
TELEGRAM_MAX_LENGTH = 4000


def call_gemini(prompt):
    api_key = os.environ["GEMINI_API_KEY"]
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{MODEL}:generateContent?key={api_key}"
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(part.get("text", "") for part in parts).strip()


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

    digest = call_gemini(prompt)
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
