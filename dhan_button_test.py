# Button -> Dhan test. Sends one Telegram button. A press sends ONE order that will not fill (Rs 0.50), then cancels it.
import csv
import io
import time
from datetime import date, timedelta
import requests

CLIENT = "{{CLIENT_ID}}"
TOKEN = "{{ACCESS_TOKEN}}"
TG = "{{TELEGRAM_TOKEN}}"
CHAT = "{{TELEGRAM_CHAT_ID}}"
BASE = "https://api.dhan.co/v2"
STRIKE = 26000
DONE = ("TRADED", "CLOSED", "TRIGGERED")
DEAD = ("REJECTED", "CANCELLED", "EXPIRED")


def tg(method, **data):
    try:
        r = requests.post("https://api.telegram.org/bot" + TG + "/" + method, json=data, timeout=25).json()
    except (requests.RequestException, ValueError) as e:
        print("telegram", method, type(e).__name__)
        return None
    if not r.get("ok"):
        print("telegram", method, r.get("description"))
    return r.get("result")


def dhan(method, path, body=None):
    """(data, error)"""
    if body is not None:
        body = dict(body, dhanClientId=CLIENT)
    try:
        r = requests.request(method, BASE + path, json=body, timeout=10,
                             headers={"access-token": TOKEN, "client-id": CLIENT, "Accept": "application/json"})
        d = r.json() if r.content else {}
    except (requests.RequestException, ValueError) as e:
        return None, "NET " + type(e).__name__
    if r.ok:
        return d, None
    d = d if isinstance(d, dict) else {}
    return None, str(d.get("errorCode") or r.status_code) + ": " + str(d.get("errorMessage") or "error")


def contract():
    best = None
    text = requests.get("https://images.dhan.co/api-data/api-scrip-master.csv", timeout=60).text
    for r in csv.DictReader(io.StringIO(text)):
        if r["SEM_EXM_EXCH_ID"] == "NSE" and r["SEM_INSTRUMENT_NAME"] == "OPTIDX" and r["SEM_TRADING_SYMBOL"].startswith("NIFTY-") \
                and r["SEM_OPTION_TYPE"] == "CE" and abs(float(r["SEM_STRIKE_PRICE"]) - STRIKE) < 0.01:
            exp = date.fromisoformat(r["SEM_EXPIRY_DATE"][:10])
            if exp >= date.today() + timedelta(days=4) and (best is None or exp < best[2]):
                best = (r["SEM_SMST_SECURITY_ID"], int(float(r["SEM_LOT_UNITS"])), exp)
    return best


def find(tag):
    d, e = dhan("GET", "/super/orders")
    for x in d or []:
        if x.get("correlationId") == tag:
            return x
    return None


def send_order(sec, lot, tag):
    """one order, never repeated. Returns the text for Telegram."""
    d, e = dhan("POST", "/super/orders", dict(correlationId=tag, transactionType="BUY", exchangeSegment="NSE_FNO", productType="INTRADAY",
                orderType="LIMIT", securityId=str(sec), quantity=lot, price=0.5, targetPrice=5.0, stopLossPrice=0.1, trailingJump=0.0))
    print("place:", d, e)
    if e and not e.startswith(("NET", "5")):
        return "Dhan பதில்: " + e + "\n(button Dhan வரைக்கும் போச்சு, Dhan order-ஐ ஏத்துக்கல)"
    oid, cancelled = (d or {}).get("orderId"), False
    for i in range(30):
        x = find(tag)
        if x:
            oid, st = x.get("orderId"), x.get("orderStatus")
            if st in DONE:
                return "⚠️ trade ஆயிடுச்சு. Dhan app-ல EXIT பண்ணுங்க\nOrder no: " + str(oid)
            if st == "REJECTED":
                return "Dhan-க்கு order போச்சு, ஆனா REJECT ஆச்சு\nகாரணம்: " + str(x.get("omsErrorDescription") or "?") + "\nOrder no: " + str(oid)
            if st in DEAD:
                return "✅ வெற்றி: button → Dhan வேலை செய்யுது\nOrder no: " + str(oid) + "\nDhan app → Orders-ல CANCELLED-னு இருக்கும்"
        if oid and i >= 12 and not cancelled:
            c, ce = dhan("DELETE", "/super/orders/" + str(oid) + "/ENTRY_LEG")
            cancelled = ce is None
            print("cancel:", c, ce)
        time.sleep(1)
    return "⚠️ order நிலை தெரியல. Dhan app → Orders-ல பார்த்து, இருந்தா CANCEL பண்ணுங்க\nOrder no: " + str(oid)


def main():
    if "{" in TG + CHAT + TOKEN + CLIENT:
        print("Variables missing")
        return
    d, e = dhan("GET", "/fundlimit")
    if e:
        print("dhan:", e)
        tg("sendMessage", chat_id=CHAT, text="❌ Dhan connect ஆகல: " + e)
        return
    bal = float(d.get("availabelBalance") or d.get("availableBalance") or 0)
    c = contract()
    if not c:
        tg("sendMessage", chat_id=CHAT, text="❌ Dhan list-ல contract இல்ல")
        return
    sec, lot, exp = c
    tag = "dt" + str(int(time.time()))
    text = "🧪 DHAN TEST\n✅ Dhan connect ஆச்சு. Balance ₹" + format(round(bal), ",") + "\nNIFTY " + exp.strftime("%d%b") + " " + str(STRIKE) + " CE, " \
        + str(lot) + " qty, ₹0.50\nஇந்த விலைக்கு trade ஆகாது. அழுத்தினா Dhan-க்கு உண்மையான order போகும், உடனே நானே cancel பண்ணுவேன்."
    m = tg("sendMessage", chat_id=CHAT, text=text, reply_markup={"inline_keyboard": [[
        {"text": "✅ TEST ORDER அனுப்பு", "callback_data": "Y" + tag}, {"text": "❌ வேண்டாம்", "callback_data": "N" + tag}]]})
    if not m:
        return
    print("button sent")
    end, offset, act = time.time() + 300, 0, None
    while not act and time.time() < end:
        for u in tg("getUpdates", offset=offset, timeout=10, allowed_updates=["callback_query"]) or []:
            offset = u["update_id"] + 1
            q = u.get("callback_query") or {}
            if q.get("data", "")[1:] == tag and str(q["from"]["id"]) == CHAT:
                act = act or q["data"][0]
            if q:
                tg("answerCallbackQuery", callback_query_id=q["id"], text="சரி")
        time.sleep(0.5)
    tg("getUpdates", offset=offset, timeout=0)
    print("press:", act)
    out = send_order(sec, lot, tag) if act == "Y" else "❌ விட்டாச்சு" if act else "⌛ நேரம் முடிஞ்சது"
    tg("editMessageText", chat_id=CHAT, message_id=m["message_id"], text=text + "\n\n" + out)
    print(out)


main()
