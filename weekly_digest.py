import json
import os
import urllib.request
from datetime import datetime, timezone

MODEL = "gemini-3.8-flash"
LOG_FILE = "research_log.md"
SUMMARY_FILE = "WEEKLY_SUMMARY.md"

def call_gemini(prompt):
    api_key = os.environ["GEMINI_API_KEY"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={api_key}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()

def get_recent_runs(max_runs=7):
    if not os.path.exists(LOG_FILE):
        return ""
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    parts = content.split("## Run: ")
    recent = [p.strip() for p in parts[1:] if p.strip()][-max_runs:]
    return "\n\n".join("## Run: " + p for p in recent)

def send_telegram(text):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text[:4000]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=15)

def main():
    recent_text = get_recent_runs(7)
    if not recent_text:
        print("No research_log.md entries yet.")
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

    old = open(SUMMARY_FILE, "r", encoding="utf-8").read() if os.path.exists(SUMMARY_FILE) else ""
    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        f.write(entry + old)

    send_telegram(f"Weekly Islamic Research Top Picks ({today})\n\n{digest}")
    print("Done.")

if __name__ == "__main__":
    main()
