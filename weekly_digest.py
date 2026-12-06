import json
import os
import urllib.request
from datetime import datetime, timezone
from google import genai

MODELS = ["gemini-3.8-flash", "gemini-4-hydrogen"]
LOG_FILE = "research_log.md"
SUMMARY_FILE = "WEEKLY_SUMMARY.md"

client = genai.Client(http_options={"timeout": 60000})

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

def generate_digest(prompt):
    last_error = None
    for model in MODELS:
        try:
            interaction = client.interactions.create(model=model, input=prompt)
            return interaction.output_text.strip()
        except Exception as e:
            last_error = e
            print(f"{model} failed: {e}")
    raise last_error

def main():
    recent_text = get_recent_runs(7)
    if not recent_text:
        print("No research_log.md entries yet.")
        return

    prompt = f"""
Review the past week of automated research notes below for an AI-assisted Islamic research workflow.
Select ONLY the Top 5 to 7 most practical, non-obvious upgrades worth actually implementing.
Drop anything generic, repetitive, or low-impact.

Format:
- Numbered list (1 to 5-7)
- For each item: a bold title, 2-sentence explanation of what to change, and why it matters.
- Keep the entire digest under 450 words so it is fast to read on a phone.

Notes:
{recent_text}
"""
    digest = generate_digest(prompt)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"## Weekly Top Picks: {today}\n\n{digest}\n\n---\n\n"

    old = ""
    if os.path.exists(SUMMARY_FILE):
        with open(SUMMARY_FILE, "r", encoding="utf-8") as f:
            old = f.read()

    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        f.write(entry + old)

    send_telegram(f"Weekly Islamic Research Top Picks ({today})\n\n{digest}")
    print("Weekly digest saved and sent.")

if __name__ == "__main__":
    main()
