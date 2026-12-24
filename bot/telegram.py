# Telegram-க்கு message அனுப்புறது. Group ID, token ரெண்டும் GitHub Secrets-ல இருக்கு.
import os, time
import requests
from tools import log

TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

def say(text):
    log("TG: " + text.replace("\n", " | "))
    for _ in range(3):
        try:
            r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", json=dict(chat_id=CHAT, text=text), timeout=20).json()
            if r.get("ok"):
                return
            log(f"telegram: {r.get('description')}")
            if r.get("error_code") in (400, 401, 403):
                return
            time.sleep((r.get("parameters") or {}).get("retry_after", 2))
        except Exception as e:                      # never print the exception text: it contains the token
            log(f"telegram: {type(e).__name__}"); time.sleep(2)
