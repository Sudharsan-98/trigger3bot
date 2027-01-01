# ஒரு signal வந்ததும்: எந்த option, என்ன message, SL மாறினா / வித்தா message, trade-ஐ data/trades.csv-ல எழுதுறது.
import json, os, time, datetime as dt
import angel, telegram
import settings as C
import strategies as X
import rules
import store
import tools as T
from tools import log, clock12

STATE = os.path.join("data", "state.json")               # காலை job-ல இருந்து மதிய job-க்கு
S = {"day": "", "tr": {}, "rd": {}, "dec": {}, "said": []}            # tr: signals of today, rd: dashboard READY list, dec: SKIP / BUY decisions

copy = [""]                                               # what state.json on GitHub holds now

def save_state():
    os.makedirs("data", exist_ok=True)
    with open(STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, default=str)
    os.replace(STATE + ".tmp", STATE)
    now = json.dumps([S["tr"], {k: dict(d, seen=0) for k, d in S["dec"].items()}, S["said"]], default=str)
    if now != copy[0] and (S["tr"] or S["dec"] or S["said"]) and store.write("state.json", dict(S, rd={})):   # a second copy outside this job
        copy[0] = now

def load_state(day):
    S.update(day=day, tr={}, rd={}, dec={}, said=[]); copy[0] = ""
    found = [store.read("state.json"), json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else None]
    found = [x for x in found if x and x.get("day") == day]
    if found:
        S.update(max(found, key=lambda x: (sum(t["closed"] for t in x["tr"].values()), len(x["tr"]), len(x["dec"]), len(x.get("said", [])), len(x["rd"])))); log(f"state: {len(S['tr'])} signals carried over")
        for t in [*S["tr"].values(), *S["rd"].values()]:
            if t["o"].get("exp"):
                t["o"]["exp"] = dt.date.fromisoformat(t["o"]["exp"])

def say_once(text):
    """Bot ON, leave: only once a day, also when the bot has to start again"""
    if text not in S["said"]:
        S["said"].append(text); telegram.say(text); save_state()

# ================= option =================
# DELTA: NIFTY 1 point நகர்ந்தா option எவ்வளவு நகரும் (ITM ஆழத்துக்கு ஏத்த மாதிரி)
DELTA = {350: .8, 300: .77, 250: .75, 200: .72, 150: .67, 100: .62, 50: .56, 0: .5, -50: .45, -100: .4}

def price(o):
    return angel.option_price(o["r"]) if o.get("r") else None

def pick_option(it, day):
    """250-350 points ITM; விலை MAX_PREMIUM-க்கு மேல இருந்தா NIFTY-க்கு கிட்ட வர்ற strike.   -> {k: strike, d: delta, exp, r, px}"""
    exp = angel.nearest_expiry(day + dt.timedelta(days=C.MIN_DAYS_TO_EXPIRY)); left = (exp - day).days if exp else 7
    deep = 350 if left >= 8 else 300 if left >= 6 else 250; atm = round(it["entry"] / 50) * 50; s = it["side"]; typ = "CE" if s > 0 else "PE"; o = {}
    for _ in range(8):
        k = atm - s * deep; r = angel.find_option(k, typ, exp) if exp else None
        if r:
            o = dict(k=k, d=DELTA[deep], r=r, exp=exp); o["px"] = price(o)
            if not o["px"] or o["px"] <= C.MAX_PREMIUM:
                return o
            deep -= max(1, int((o["px"] - C.MAX_PREMIUM) // 38)) * 50
        elif not o:
            return dict(k=k, d=DELTA[deep])
        else:
            deep -= 50
        if deep < -100:
            break
        time.sleep(0.4)
    log(f"no option under {C.MAX_PREMIUM} for {it['key']}"); o.pop("px", None)
    return o

def ready_option(it):
    """the option already shown as READY on the dashboard, so message and dashboard name the same strike"""
    r = S["rd"].get(f"{base(it['key'])}{it['side']}")
    if not r or not r["o"].get("r") or abs(r["at"] - it["entry"]) > 75:
        return None
    o = dict(r["o"]); o["px"] = price(o)
    return o if o["px"] and o["px"] <= C.MAX_PREMIUM else None

def base(key):
    return "gapc" if key == "gapp" else key

# ================= messages =================
def rs(x):
    return "₹0" if round(x) == 0 else f"{'+' if x >= 0 else '−'}₹{abs(x):,.0f}"

def option_name(it, o):
    return (f"{o['exp'].day} {o['exp']:%b} " if o.get("exp") else "") + f"{o['k']} {'CE' if it['side'] > 0 else 'PE'}"

def buy_text(it, o, t):
    when = f"Target: ₹{t['tg_px']:.0f}" if t.get("tg_px") else "விற்க: message வரும்" if it["key"] in ("piv", "vwap") \
        else f"விற்க: {clock12(X.sell_minute(it['key'], it['t_in']))} மணிக்கு"
    return f"BUY {option_name(it, o)}\nவிலை: ₹{o['px']:.0f}\nSL: ₹{t['sl_px']:.0f}\n{when}\n{C.NAMES[it['key']]}"

def sl_text(it, o, px):
    return f"{option_name(it, o)}\nSL-ஐ ₹{px:.0f}-க்கு மாத்து\n{C.NAMES[it['key']]}"

def hold_text(it, o, t):
    """2nd signal on the same side: keep the option, with a new SL and a new time to sell"""
    u = it["until"]; when = f"Target: ₹{t['tg_px']:.0f}" if t.get("tg_px") else "விற்க: message வரும்" if any(p["key"] in ("piv", "vwap") and p["state"] != "closed" for p in it["parts"]) \
        else f"விற்க: {clock12(X.sell_minute(u['key'], u['t_in']))} மணிக்கு"
    return f"HOLD {option_name(it, o)}\nவிற்காம வெச்சிருங்க\nSL: ₹{t['sl_now']:.0f}\n{when}\n{C.NAMES[it['parts'][-1]['key']]}"

def sell_text(it, o, cur):
    if not cur:
        return f"SELL {option_name(it, o)}\nஇப்பவே வித்துடு\n{C.NAMES[it['key']]}"
    x = (cur - o["px"]) * C.LOT - C.COST
    return f"SELL {option_name(it, o)} ₹{cur:.0f}\n{'லாபம்' if x >= 0 else 'நஷ்டம்'} {rs(x)}\n{C.NAMES[it['key']]}"

def summary_text():
    a = [(t["out"] - t["o"]["px"]) * C.LOT - C.COST for t in S["tr"].values() if t.get("out") and t["o"].get("px")]
    return f"இன்று: {len(a)} trade, {'லாபம்' if sum(a) >= 0 else 'நஷ்டம்'} {rs(sum(a))}" if a else "இன்று trade இல்ல"

# ================= entry, SL move, exit =================
def new_signal(it, day, now_min):
    o = ready_option(it) or pick_option(it, day); d = o["d"]
    t = S["tr"][it["id"]] = dict(o=o, st="late", key=it["key"], side=it["side"], closed=False, t_in=it["t_in"])
    if o.get("px"):
        t["sl_px"] = max(o["px"] - d * abs(it["entry"] - it["sl"]), 1)
        tg = it.get("tg") or (it["entry"] + 1.5 * abs(it["entry"] - it["csl"]) if it["key"] == "cl" else None)
        if tg:
            t["tg_px"] = o["px"] + d * abs(tg - it["entry"])
    if it["t_in"] >= now_min - C.LATE_MINUTES and it["state"] != "closed" and o.get("px"):
        t["st"] = "sent"; telegram.say(buy_text(it, o, t))
    else:
        log(f"no message for {it['id']}: late or no option price")
    save_state()

def follow(it, t):
    """SL moves and the exit. Messages only for entries that were sent; the others are only logged"""
    o = t["o"]; sent = t["st"] == "sent"
    def move(px):
        if sent:
            t["sl_now"] = px; telegram.say(sl_text(it, o, px))
    if it.get("parts") and it["state"] == "closed":
        pass
    elif it.get("parts"):          # joined by a 2nd signal: one SL and one target for the whole trade
        px = lambda level: max(o["px"] + o["d"] * (level - it["entry"]) * it["side"], 1)
        if not o.get("px"):
            pass
        elif t.get("parts") != len(it["parts"]):
            t.update(parts=len(it["parts"]), stop=it["stop"], sl_now=px(it["stop"])); t.pop("tg_px", None)
            if it["goal"]: t["tg_px"] = px(it["goal"])
            text = hold_text(it, o, t); same = text.rsplit("\n", 1)[0]
            if sent and same != t.get("told"):            # a 3rd signal that changes nothing: no message
                t["told"] = same; telegram.say(text)
        elif abs(it["stop"] - t["stop"]) >= C.SL_MESSAGE_STEP and T.mins(T.now()) < C.LAST_SL_MESSAGE:
            t["stop"] = it["stop"]; move(px(it["stop"]))
    elif it["key"] == "pdh":
        r = it["t_raw"]
        for tag, mm in (("be", r["be_m"]), ("lk", r["lock_m"])):
            if mm and not t.get(tag) and (r["open"] or r["xm"] > mm):
                t[tag] = True
                if sent: move(o["px"] if tag == "be" else o["px"] + o["d"] * r["R"])
    elif it.get("moves") and it["state"] == "open":
        sl = it["moves"][-1][1]
        if abs(sl - t.get("last_sl", it["sl"])) >= C.SL_MESSAGE_STEP:
            t["last_sl"] = sl
            if sent: move(o["px"] + o["d"] * (sl - it["entry"]) * it["side"])
    if it["state"] == "closed":
        cur = price(o); t.update(closed=True, out=cur, why=it.get("why", ""), t_out=it.get("t_out")); write_trade(it, o, cur)
        if sent:
            telegram.say(sell_text(it, o, cur))
    save_state()

def write_trade(it, o, cur):
    os.makedirs("data", exist_ok=True); new = not os.path.exists(rules.TRADES); px = o.get("px")
    with open(rules.TRADES, "a", encoding="utf-8") as f:
        if new:
            f.write("date,setup,type,option,entry_time,nifty_entry,nifty_sl,exit_time,exit_reason,nifty_points,option_buy,option_sell,rs_total\n")
        f.write(f"{S['day']},{C.NAMES[it['key']]},{'CE' if it['side'] > 0 else 'PE'},{o['r']['symbol'] if o.get('r') else ''},{T.hhmm(it['t_in'])},"
                f"{it['entry']:.1f},{it['sl']:.1f},{T.hhmm(it.get('t_out') or 0)},{it.get('why', '')},{it.get('pts', 0):+.1f},"
                f"{px or ''},{cur or ''},{round((cur - px) * C.LOT) if cur and px else ''}\n")
