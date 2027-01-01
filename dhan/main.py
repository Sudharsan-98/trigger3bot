# AUTO ORDER: bot (GitHub) signal -> Dhan order.  BUY 1 lot with SL + target, move SL / target when the bot moves them (HOLD), SELL.  Only options are bought; nothing is sold that is not held.
# MODE "TEST": shows in the terminal what it would do, sends no order.   MODE "LIVE": real orders.
import csv
import io
import time
from datetime import datetime, date, timedelta, timezone
import requests

MODE = "TEST"
LOTS = 1
MAX_PRICE = 460          # never pay more than this for an option
MAX_BUYS = 3             # a day
LATE = 5                 # minutes: an older signal is not bought
TRIES = ((0.03, 40), (0.08, 40))     # (pay up to this much above the bot's price, seconds to wait for the fill)
SL_ROOM = 15             # Rs: the SL at Dhan sits this much below the bot's SL. The bot sells at its own SL (a NIFTY level); this one is for when the bot is down
NO_ENTRY, SELL_ALL = 14 * 60 + 6, 15 * 60 + 14

CLIENT = "{{CLIENT_ID}}"
TOKEN = "{{ACCESS_TOKEN}}"
TG = "{{TELEGRAM_TOKEN}}"
CHAT = "{{TELEGRAM_CHAT_ID}}"
BASE = "https://api.dhan.co/v2"
REPO = "https://github.com/Sudharsan-98/trigger3bot"
RAW = "https://raw.githubusercontent.com/Sudharsan-98/trigger3bot/"
SCRIP = "https://images.dhan.co/api-data/api-scrip-master.csv"
LIVE = MODE == "LIVE"
FILLED = ("TRADED", "CLOSED", "TRIGGERED")
EMPTY = ("DH-907", "DH-1111")          # Dhan: no data = no order yet today
DEAD = ("REJECTED", "CANCELLED", "EXPIRED")


def now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30)))


def minute():
    return now().hour * 60 + now().minute


def log(*a):
    print(now().strftime("%H:%M:%S"), *a, flush=True)


def say(text):
    log(text)
    if LIVE and "{" not in TG + CHAT:
        for _ in range(3):
            try:
                if requests.post("https://api.telegram.org/bot" + TG + "/sendMessage", json={"chat_id": CHAT, "text": text}, timeout=10).ok:
                    return
            except requests.RequestException:
                pass
            time.sleep(1)


def tick(x):
    return max(0.05, round(round(x / 0.05) * 0.05, 2))


# ---------------- Dhan ----------------
def dhan(method, path, body=None):
    """(data, error). Anything that changes something is refused unless MODE is LIVE"""
    if method != "GET" and not LIVE:
        return None, "TEST"
    d, e = ask(method, path, body)
    for _ in range(3):
        if method != "GET" or not unsure(e):             # only questions are repeated, never an order
            break
        time.sleep(1)
        d, e = ask(method, path, body)
    return d, e


def ask(method, path, body):
    try:
        r = requests.request(method, BASE + path, json=dict(body, dhanClientId=CLIENT) if body is not None else None, timeout=10,
                             headers={"access-token": TOKEN, "client-id": CLIENT, "Accept": "application/json"})
        d = r.json() if r.content else {}
    except (requests.RequestException, ValueError) as e:
        return None, "NET " + type(e).__name__
    if r.ok:
        return d, None
    d = d if isinstance(d, dict) else {}
    return None, ("5xx " if r.status_code >= 500 else "") + str(d.get("errorCode") or r.status_code) + ": " + str(d.get("errorMessage") or "error")


def unsure(e):
    """True when the order may have reached Dhan although there was no clear answer"""
    return bool(e) and e.startswith(("NET", "5"))


def super_order(tag=None, oid=None):
    """(the order or None, error)"""
    d, e = dhan("GET", "/super/orders")
    if e and e.startswith(EMPTY):
        d, e = [], None
    if e:
        return None, e
    return next((x for x in d or [] if (oid and str(x.get("orderId")) == str(oid)) or (tag and x.get("correlationId") == tag)), None), None


def plain_order(oid, tag):
    d, e = dhan("GET", "/orders/" + str(oid) if oid else "/orders/external/" + tag)
    d = d[0] if isinstance(d, list) and d else d
    return (d if isinstance(d, dict) and d.get("orderStatus") else None), e


def low(sl):
    """the SL price for Dhan"""
    return tick(sl - SL_ROOM)


def goal(t):
    """the target price for Dhan; far away when the strategy has none (the bot then says when to sell)"""
    return tick(t.get("tg_px") or t["o"]["px"] * 2.5)


def ended(x):
    """True when the target or the SL of this order has sold"""
    return bool(x) and (x.get("orderStatus") == "CLOSED" or any(g.get("legName") != "ENTRY_LEG" and g.get("orderStatus") == "TRADED" for g in x.get("legDetails") or []))


def how(x):
    """which leg has sold"""
    g = next((g for g in (x or {}).get("legDetails") or [] if g.get("legName") != "ENTRY_LEG" and g.get("orderStatus") == "TRADED"), {})
    return {"TARGET_LEG": "target-ல விற்றாச்சு 🎯", "STOP_LOSS_LEG": "SL-ல விற்றாச்சு"}.get(g.get("legName"), "SL / target-ல மூடியாச்சு")


def held(sec):
    d, e = dhan("GET", "/positions")
    if e:
        return None, e
    q = [int(p.get("netQty") or 0) for p in d or [] if str(p.get("securityId")) == str(sec)]
    return (sum(q), None) if q else (None, "position தெரியல")      # bought today, so Dhan must show it


def options():
    """{(expiry, strike, CE/PE): (security id, lot)} of NIFTY"""
    o = {}
    for r in csv.DictReader(io.StringIO(requests.get(SCRIP, timeout=60).text)):
        if r["SEM_EXM_EXCH_ID"] == "NSE" and r["SEM_INSTRUMENT_NAME"] == "OPTIDX" and r["SEM_TRADING_SYMBOL"].startswith("NIFTY-"):
            o[r["SEM_EXPIRY_DATE"][:10], round(float(r["SEM_STRIKE_PRICE"])), r["SEM_OPTION_TYPE"]] = (r["SEM_SMST_SECURITY_ID"], int(float(r["SEM_LOT_UNITS"])))
    return o


# ---------------- signal ----------------
seen = {"sha": None, "data": None}


def signals():
    """today's trades of the bot {id: trade}, None when GitHub gave no answer"""
    try:
        refs = requests.get(REPO + ".git/info/refs?service=git-upload-pack", timeout=8).text
        sha = [x.split()[0][-40:] for x in refs.split("\n") if x.endswith("refs/heads/dash-new")][0]
        if sha != seen["sha"]:
            seen["data"] = requests.get(RAW + sha + "/state.json", timeout=8).json()
            seen["sha"] = sha
    except (requests.RequestException, ValueError, IndexError):
        return None
    d = seen["data"]
    return d["tr"] if d.get("day") == now().date().isoformat() else {}


def name(t):
    return str(t["o"]["k"]) + (" CE" if t["side"] > 0 else " PE")


# ---------------- buy ----------------
def buy(t, tag, sec, qty, first):
    """(order id or None, price paid, reason). One try is over (filled or surely cancelled) before the next one starts"""
    px, why = t["o"]["px"], ""
    for n, (room, wait) in enumerate(TRIES, first):      # a number is never used twice, also not after a restart
        limit = tick(min(px * (1 + room), MAX_PRICE))
        d, e = dhan("GET", "/fundlimit")
        cash = float((d or {}).get("availabelBalance", (d or {}).get("availableBalance", 0)) or 0)
        if not e and cash < limit * qty:
            return None, 0, "பணம் பத்தல: ₹" + str(round(cash)) + " இருக்கு, ₹" + str(round(limit * qty)) + " வேணும்"
        d, e = dhan("POST", "/super/orders", dict(correlationId=tag + str(n), transactionType="BUY", exchangeSegment="NSE_FNO", productType="INTRADAY",
                    orderType="LIMIT", securityId=str(sec), quantity=qty, price=limit, targetPrice=goal(t),
                    stopLossPrice=low(t.get("sl_now") or t["sl_px"]), trailingJump=0.0))
        oid = (d or {}).get("orderId")
        if e and not unsure(e):
            return None, 0, e
        x, end, asked = None, time.time() + wait, False
        while time.time() < end + 20:
            y, _ = super_order(tag + str(n), oid)
            x = y or x
            if x:
                oid, st = x["orderId"], x.get("orderStatus")
                if st in FILLED or (st in DEAD and int(x.get("filledQty") or 0) > 0):
                    return oid, float(x.get("averageTradedPrice") or 0) or limit, ""
                if st in DEAD:
                    why = x.get("omsErrorDescription") or "விலை கிடைக்கல"
                    break
            if time.time() > end and oid and not asked:
                asked = dhan("DELETE", "/super/orders/" + str(oid) + "/ENTRY_LEG")[1] is None
            time.sleep(1)
        else:
            return None, 0, "order நிலை தெரியல"
        if x.get("orderStatus") == "REJECTED":
            return None, 0, why
    return None, 0, why


# ---------------- sell ----------------
def sell(m, ref, only_legs=False):
    """(True, text) when nothing is held any more. only_legs: he sold by hand, just remove SL and target. Never sends a second sell order while an earlier one may still be alive"""
    x, e = super_order(oid=m["oid"])
    if e:
        return False, e
    if ended(x):
        return True, how(x)
    for leg in ("TARGET_LEG", "STOP_LOSS_LEG"):          # a leg left alive could sell again later
        dhan("DELETE", "/super/orders/" + str(m["oid"]) + "/" + leg)
    time.sleep(1)
    x, e = super_order(oid=m["oid"])
    if ended(x):
        return True, how(x)
    alive = [g.get("legName") for g in (x or {}).get("legDetails") or [] if g.get("legName") != "ENTRY_LEG" and g.get("orderStatus") not in FILLED + DEAD]
    if e or alive:
        return False, e or "SL / target cancel ஆகல"
    if only_legs:
        return True, "நீங்க விற்றாச்சு, SL / target cancel"
    for cut in (0.97, 0.9, 0.8):
        if m.get("sell"):                                # the order of an earlier try: must be over
            y, e = plain_order(*m["sell"])
            if e or not y:
                return False, e or "sell order நிலை தெரியல"
            if y["orderStatus"] not in FILLED + DEAD:
                dhan("DELETE", "/orders/" + str(y["orderId"]))
                time.sleep(1)
                y, e = plain_order(*m["sell"])
                if e or not y or y["orderStatus"] not in FILLED + DEAD:
                    return False, "sell order cancel ஆகல"
            m["sell"] = None
        q, e = held(m["sec"])
        if e:
            return False, e
        if q <= 0:
            return True, "விற்றாச்சு"
        m["n"] = m.get("n", 0) + 1
        tag = m["tag"] + "s" + str(m["n"])
        d, e = dhan("POST", "/orders", dict(correlationId=tag, transactionType="SELL", exchangeSegment="NSE_FNO", productType="INTRADAY", orderType="LIMIT",
                    validity="DAY", securityId=str(m["sec"]), quantity=min(q, m["qty"]), price=tick(ref * cut), triggerPrice=0.0, disclosedQuantity=0,
                    afterMarketOrder=False))
        if e and not unsure(e):
            return False, e
        m["sell"] = ((d or {}).get("orderId"), tag)
        for _ in range(8):
            time.sleep(1)
            y, _e = plain_order(*m["sell"])
            if y and y["orderStatus"] in FILLED:
                return True, "விற்றாச்சு ₹" + str(y.get("averageTradedPrice") or "")
            if y and y["orderStatus"] in DEAD:
                break
    return False, "இன்னும் விற்கல"


# ---------------- every few seconds ----------------
def start(i, t, mine, opt):
    """a new signal: take it, take over an order of an earlier run, or leave it"""
    tag = "b" + now().strftime("%d%m") + i
    key = (str(t["o"].get("exp"))[:10], int(t["o"]["k"]), "CE" if t["side"] > 0 else "PE")
    sec, lot = opt.get(key, (None, 0))
    m = dict(tag=tag, sec=sec, qty=lot * LOTS, oid=None, sl=t.get("sl_now") or t.get("sl_px"), open=False, tell=0)      # no SL / target noted for an order taken over: follow() sets both again
    first = 0
    for n in range(8 if LIVE else 0):
        x, e = super_order(tag + str(n))
        if e:
            return                                       # Dhan gave no answer: look again in a few seconds, buy nothing blindly
        first = n + 1 if x else first
        if x and (x.get("orderStatus") in FILLED or (x.get("orderStatus") in DEAD and int(x.get("filledQty") or 0) > 0)):
            m.update(oid=x["orderId"], open=True)
            log("earlier order taken over:", name(t), x["orderId"])
        elif x and x.get("orderStatus") not in DEAD:
            dhan("DELETE", "/super/orders/" + str(x["orderId"]) + "/ENTRY_LEG")
            return
    mine[i] = m
    if m["open"] or t["closed"] or t.get("st") != "sent":
        return
    if minute() - t["t_in"] > LATE or not t["o"].get("px") or not sec or t["o"]["px"] > MAX_PRICE or any(z["open"] for z in mine.values()) \
            or sum(bool(z["oid"]) for z in mine.values()) >= MAX_BUYS:
        log("not bought:", name(t), "late / no price / no contract / another trade open")
        return
    if not LIVE:
        m.update(oid="TEST", open=True)
        log("TEST: BUY", name(t), "id", sec, "qty", m["qty"], "limit", tick(min(t["o"]["px"] * (1 + TRIES[0][0]), MAX_PRICE)), "SL", low(m["sl"]), "target", goal(t))
        m.update(STOP_LOSS_LEG=low(m["sl"]), TARGET_LEG=goal(t))
        return
    oid, paid, why = buy(t, tag, sec, m["qty"], first)
    m.update(oid=oid, open=bool(oid), STOP_LOSS_LEG=low(m["sl"]), TARGET_LEG=goal(t))
    say("✅ Auto BUY " + name(t) + " ₹" + str(round(paid, 1)) if oid else "⚠️ Auto: " + name(t) + " வாங்கல. " + why + ". Dhan app-ல Orders பாருங்க")


def short(t, m):
    """sold by hand and by the SL / target in the same seconds: tell him at once"""
    q = held(m["sec"])[0]
    if q is not None and q < 0:
        say("🚨 Auto: " + name(t) + " ரெண்டு தடவை வித்திருக்கு (" + str(q) + "). Dhan app-ல Positions-ல இப்பவே EXIT பண்ணுங்க")


def follow(t, m):
    """SL moves and the exit of an open trade"""
    if time.time() < m.get("next", 0):
        return
    if t["closed"] or minute() >= SELL_ALL:
        if not LIVE:
            m["open"] = False
            log("TEST: SELL", name(t), "bot price", t.get("out"))
            return
        ok, text = sell(m, t.get("out") or m["sl"])
        if ok:
            m["open"] = False
            say("✅ Auto SELL " + name(t) + ": " + text)
        else:
            m["tell"] += 1
            m["next"] = time.time() + 5
            if m["tell"] in (2, 12, 60):
                say("⚠️ Auto: " + name(t) + " விற்க முடியல (" + text + "). Dhan app-ல இப்பவே EXIT பண்ணுங்க")
        return
    if LIVE and time.time() >= m.get("look", 0):         # still held at Dhan?
        m["look"] = time.time() + 5
        x, e = super_order(oid=m["oid"])
        m["dark"] = m.get("dark", 0) + 1 if e else 0
        if m["dark"] == 20:
            say("⚠️ Auto: Dhan பதில் இல்ல (" + e + "). Dhan app-ல " + name(t) + " பாருங்க")
        if ended(x):
            m["open"] = False
            say("✅ Auto SELL " + name(t) + ": " + how(x))
            short(t, m)
            return
        q = held(m["sec"])[0]
        m["flat"] = m.get("flat", 0) + 1 if not e and q is not None and q <= 0 else 0      # he sold it by hand
        if m["flat"] >= 2:
            ok, text = sell(m, 0, only_legs=True)
            if ok:
                m["open"] = False
                say("✅ Auto: " + name(t) + " " + text)
                short(t, m)
            return
    m["sl"] = t.get("sl_now") or t["sl_px"]
    for leg, field, word, px in (("STOP_LOSS_LEG", "stopLossPrice", "SL", low(m["sl"])), ("TARGET_LEG", "targetPrice", "Target", goal(t))):
        if m.get(leg) == px:
            continue
        body = dict(orderId=str(m["oid"]), legName=leg)
        body[field] = px
        if leg == "STOP_LOSS_LEG":
            body["trailingJump"] = 0.0
        e = dhan("PUT", "/super/orders/" + str(m["oid"]), body)[1] if LIVE else None
        if not e:
            log(word, m.get(leg), "->", px)
            m[leg] = px
            continue
        m["next"] = time.time() + 10
        x = super_order(oid=m["oid"])[0]
        if ended(x):
            m["open"] = False
            say("✅ Auto SELL " + name(t) + ": " + how(x))
            return
        m[word] = m.get(word, 0) + 1
        if m[word] in (3, 30):
            say("⚠️ Auto: " + name(t) + " " + word + " மாத்த முடியல (" + e + "). Dhan-ல " + word + "-ஐ ₹" + str(round(px)) + "-க்கு மாத்துங்க")


def main():
    if "{" in CLIENT + TOKEN:
        log("❌ CLIENT_ID / ACCESS_TOKEN இல்ல")
        return
    if now().weekday() > 4:
        log("market leave")
        return
    d, e = dhan("GET", "/fundlimit")
    log("MODE", MODE, "| Dhan:", e or "✅")
    if e:
        say("⚠️ Auto order ஆரம்பிக்கல: " + e)
        return
    for p in ("/super/orders", "/positions"):            # both must be readable before anything is bought
        d, e = dhan("GET", p)
        log(p, e or str(len(d or [])) + " " + str(sorted((d or [{}])[0])))
    opt, mine, quiet = options(), {}, 0
    log("options:", len(opt))
    while minute() < 15 * 60 + 20:
        tr = signals()
        quiet = quiet + 1 if tr is None else 0
        if quiet in (30, 300):
            say("⚠️ Auto: bot signal படிக்க முடியல")
        for i, t in (tr if tr is not None else (seen["data"] or {}).get("tr", {})).items():
            if i not in mine and tr is not None:
                start(i, t, mine, opt)
            if i in mine and mine[i]["open"]:
                follow(t, mine[i])
        if minute() >= NO_ENTRY and tr is not None and not any(m["open"] for m in mine.values()):
            break
        time.sleep(5)
    log("முடிஞ்சது. open:", [i for i, m in mine.items() if m["open"]])


if __name__ == "__main__":
    main()
