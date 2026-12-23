# NIFTY button bot. PAPER unless DHAN_LIVE=YES (never set on GitHub). Final strategy = the 7 setups of bot v2 + changes 1-6 + the 4 new setups (23 Dec 2026) below.
# Entry message -> Telegram buttons -> press = PAPER order (option LTP noted). Real orders: only through dhan_exec.py, only with DHAN_LIVE=YES.
# The bot v2 files beside this one are unmodified copies; the 4 changes are applied here, in memory only.
import os, sys, json, time, threading, inspect, datetime as dt
import requests
import pdh_bot as P
import pdh_engine as E
import v2_engine as V
import bot_v2 as B
import dhan_exec as X

PART = os.environ.get("PART", "p1")        # p1 = morning job, p2 = afternoon job, button = test the button only, replay = one past day
PRESS_SEC = 120                            # a button works for 2 minutes
MAX_UP = 0.04                              # reject if the option is already > 4% above the signal price
LATE_MIN = 3                               # after a restart: signals older than this get no button
P1_END, P2_END = 752, 920                  # 12:32 / 15:20
STATE = os.path.join("data", "state.json")
MYLOG = os.path.join("data", "btn_my_trades.csv")
B.LOG = os.path.join("data", "btn_signals.csv")
log = P.log

# ---------------- final strategy (22 Dec 2026): changes on top of bot v2 ----------------
AUTO = os.environ.get("SIGNALS") == "1" and not X.LIVE                       # messages only: entry, SL moves, exit. No button, no order
REAL = X.LIVE                                                               # True only on Dhan Cloud with DHAN_LIVE=YES
V.MAX_OPEN = int(os.environ.get("MAX_OPEN") or 1)                           # 1. one trade at a time (capital)
V.OVL["pdh"]["sl"] = 0.2                                                    # 5. PDH stop max 0.2 ATR (was 0.3)
V.MONTH_STOP_PER_LOT = 8000                                                 # 6. month stop -8,000 (was -6,000)
_cl0, _sig0, _sim0 = V._close_loc, V.signals, V.simulate
V._close_loc = lambda f, prev, atr: None if prev[0] - prev[1] > 1.2 * atr else _cl0(f, prev, atr)   # 2.
DAILY = {}                                                                  # facts of earlier days for change 4
B.HEAD.update(burst="⚡ BIG CANDLE SCALP", n3="🔄 COUNTER TREND")
B.SHORT.update(burst="Big Candle", n3="Counter Trend")
B.XWHY["TIME"] = "⏱ நேரம் முடிஞ்சது"
V.NAMES.update(burst="Big Candle Scalp", n3="Counter Trend")

def daily_facts(rows):
    """rows: [(date, o, h, l, c)] of earlier days, oldest first"""
    if len(rows) < 20:
        return {}
    return dict(po=rows[-1][1], pc=rows[-1][4], adr=sum(r[2] - r[3] for r in rows[-14:]) / 14, m20=sum(r[4] for r in rows[-20:]) / 20)

def sig_burst(b, upto):
    """3. big 5-min candle, 10:15-13:00: SL 30, target 50, 1 hour (points at NIFTY 25500)"""
    f = V.agg(b, 5, upto); k = 25500 / b[0][1]
    for q in range(12, min(45, len(f))):
        z = f[q]; rg = z[2] - z[3]; av = sum(y[2] - y[3] for y in f[q - 12:q]) / 12
        if rg * k < 25 or rg < 3.2 * av:
            continue
        pos = (z[4] - z[3]) / rg; s = 1 if pos >= 0.75 else -1 if pos <= 0.25 else 0
        if s:
            return dict(key="burst", t=z[0] + 5, side=s, kk=k, slf=lambda e, s=s: e - s * 30 / k,
                        exit=dict(k="target", r=5 / 3), skip=None, lots=1)
    return None

def sig_n3(b):
    """4. counter-trend gap: SL 70 (at NIFTY 25500), exit 15:09"""
    q = DAILY
    if not q:
        return None
    o = b[0][1]; adr = q["adr"]; body = q["pc"] - q["po"]; g = o - q["pc"]; k = 25500 / o
    s = 1 if (q["pc"] < q["m20"] and body > .3 * adr and g > .1 * adr) else \
        -1 if (q["pc"] > q["m20"] and body < -.3 * adr and g < -.1 * adr) else 0
    if not s:
        return None
    lv = o + s * .4 * adr
    for x in b:
        if 556 <= x[0] < 780 and (x[2] >= lv if s > 0 else x[3] <= lv):
            return dict(key="n3", t=x[0] + 1, side=s, slf=lambda e, s=s: e - s * 70 / k, exit=dict(k="eod", eod=909), skip=None, lots=1)
    return None

# ---- 4 new setups (23 Dec 2026). All points are in ATR (average day range of 14 days); SL never wider than 100 points ----
NEW = {"quiet": ("🌙 QUIET DAY PUSH", "Quiet Day"), "uturn": ("↩️ U-TURN 12:15", "U-Turn"), "gapc": ("🌊 BIG GAP WAKE-UP", "Big Gap"),
       "gapp": ("🌊 BIG GAP WAKE-UP", "Big Gap"), "morn": ("🌅 MORNING TURN", "Morning Turn")}
B.HEAD.update({k: v[0] for k, v in NEW.items()}); B.SHORT.update({k: v[1] for k, v in NEW.items()})
V.NAMES.update({k: v[0].split(" ", 1)[1].title() for k, v in NEW.items()})
HOLD = {"quiet": 180, "morn": 180}                                          # minutes; the others exit at 15:10
SECOND = ("pdh", "gapc", "gapp")                                            # may be taken once more after the day's first loss
OLD = {}                                                                    # facts of earlier days, from their 1-min candles
_hist0, _lim0 = B.history_1m, V.sl_limit
V.sl_limit = lambda key, atr: 1e9 if key in NEW else _lim0(key, atr)        # their SL is handled in sim_new
_src = inspect.getsource(B.book); _a = 'it["key"] == "pdh" and len(losses) == 1'
assert _src.count(_a) == 1, "bot_v2.book changed: check the second-chance rule"
B.SECOND = SECOND; exec(_src.replace(_a, 'it["key"] in SECOND and len(losses) == 1'), B.__dict__)       # in memory only

def five(b):
    """{0: (o, h, l, c), ...} 5-min candles by position (0 = 9:15)"""
    return {(x[0] - 555) // 5: x[1:] for x in V.agg(b, 5)}

def range30(f, q):
    z = [f[i] for i in range(q - 5, q + 1) if i in f]
    return max(x[1] for x in z) - min(x[2] for x in z) if z else None

def old_facts(days):
    """days: {date: [(m, o, h, l, c)]} full earlier sessions"""
    dl = sorted(days)[-20:]
    if len(dl) < 20:
        return {}
    y = days[dl[-1]]; f = list(five(y).values()); r30 = [five(days[d]) for d in dl]
    norm = {q: sum(v) / len(v) for q in range(5, 57) for v in [[x for x in (range30(g, q) for g in r30) if x is not None]] if v}
    return dict(c1=y[-1][4], hi=max(x[2] for x in y), lo=min(x[3] for x in y), c5=days[dl[-5]][-1][4],
                avg=sum((x[1] + x[2] + x[3]) / 3 for x in f) / len(f), oc10=sum(days[d][-1][4] - days[d][0][1] for d in dl[-10:]), norm=norm)

def _history(obj, *a, **k):
    h = _hist0(obj, *a, **k); today = P.now().date().isoformat()
    OLD.clear(); OLD.update(old_facts({d: x for d, x in h.items() if d < today}))
    log(f"new setups: {'ready' if OLD else 'OFF, history too short'} ({len(h)} days)")
    return h
B.history_1m = _history

def sig_new(b, upto, ctx):
    q = OLD
    if not q:
        return []
    a = ctx["atr"]; o = b[0][1]; out = []
    def add(key, t, s):
        w = min((.35 * a), 100)
        out.append(dict(key=key, t=t, side=s, w=w, slf=lambda e: e - s * w, exit=dict(k="new"), skip=None, lots=1))
    def at(m):                                                              # last price before minute m, once that minute has come
        return [x for x in b if x[0] < m][-1][4] if upto >= m else None
    pos = (q["c1"] - q["lo"]) / max(q["hi"] - q["lo"], 1) - .5; side = 1 if pos > .2 else -1 if pos < -.2 else 0
    # 1. Quiet Day Push: small yesterday, strong close, price goes 0.3 ATR beyond today's open before 13:00
    if side and q["hi"] - q["lo"] < .7 * a:
        for x in b:
            if 556 <= x[0] < 780 and (x[2] - o >= .3 * a if side > 0 else o - x[3] >= .3 * a):
                add("quiet", x[0] + 1, side); break
    # 2. U-Turn 12:15: 5-day fall and a weak close yesterday, but today is up at 12:15 (and the mirror)
    p = at(735)
    if p is not None:
        for s in (1, -1):
            if s * (o - q["c5"]) < -a and s * (q["c1"] - q["avg"]) < -.1 * a and s * (p - o) > .12 * a:
                add("uturn", 735, s)
    # 3. Big Gap Wake-up: gap over 0.7 ATR, market slow for a while, then fast: go with that move
    if abs(o - q["c1"]) > .7 * a:
        f = five([x for x in b if x[0] < 555 + (upto - 555) // 5 * 5]); sp = {}
        for i in f:
            r = range30(f, i)
            if i >= 5 and r is not None and q["norm"].get(i): sp[i] = r / q["norm"][i]
        for s in (1, -1):
            for i in range(12, 55):
                v = [sp[j] for j in range(max(5, i - 12), i - 5) if j in sp]
                if i in sp and i - 5 in f and v and sp[i] > 1.2 and sum(v) / len(v) < .9 and s * (f[i][3] - f[i - 5][0]) > .1 * a:
                    add("gapc" if s > 0 else "gapp", 560 + i * 5, s); break
    # 4. Morning Turn 9:45: ten days of falling sessions, strong close yesterday, up at 9:45 (and the mirror)
    p = at(585)
    if p is not None and side and side * q["oc10"] < -.28 * a and side * (p - o) > .05 * a:
        add("morn", 585, side)
    return out

def sim_new(b, sig, last_px=None):
    s, w, key = sig["side"], sig["w"], sig["key"]; bb = [x for x in b if x[0] >= sig["t"]]
    e = bb[0][1] if bb else last_px
    if e is None:
        return None
    sl = e - s * w; base = dict(entry=e, sl=sl, csl=sl, R=w, moves=[], tg=None)
    if not bb:
        return dict(base, state="pending")
    end = min(sig["t"] + HOLD.get(key, 400) - 1, 910); st = -w; best = 0.
    for m, o, h, l, c in bb:
        ad, fv, op = (l - e, h - e, o - e) if s > 0 else (e - h, e - l, e - o)
        if ad <= st:
            p = st if m == sig["t"] else min(st, op)
            return dict(base, csl=e + s * st, state="closed", t_out=m + 1, exit=e + s * p, why="BE" if st == 0 else "SL")
        best = max(best, fv)
        if key != "uturn" and st < 0 and best >= w * .3 / .35:              # after +0.3 ATR: SL to the entry price
            st = 0.; base["moves"].append((m + 1, e))
        if m >= end:
            return dict(base, csl=e + s * st, state="closed", t_out=m + 1, exit=c, why="TIME" if key in HOLD else "EOD")
    return dict(base, csl=e + s * st, state="open", last=bb[-1][4])

def signals(b, upto, ctx, reg, pdh_raw_times=()):
    out, raw = _sig0(b, upto, ctx, reg, pdh_raw_times)
    if b:
        out = out + [s for s in (sig_burst(b, upto), sig_n3(b)) if s] + sig_new(b, upto, ctx)
    return out, raw
V.signals = signals

def simulate(b, sig, last_px=None):
    if sig["key"] in NEW:
        return sim_new(b, sig, last_px)
    if sig["key"] != "burst":
        return _sim0(b, sig, last_px)
    s, k = sig["side"], sig["kk"]; bb = [x for x in b if x[0] >= sig["t"]]
    e = bb[0][1] if bb else last_px
    if e is None:
        return None
    sl, tg = e - s * 30 / k, e + s * 50 / k
    base = dict(entry=e, sl=sl, csl=sl, R=30 / k, moves=[], tg=tg)
    if not bb:
        return dict(base, state="pending")
    for m, o, h, l, c in bb:
        if (l <= sl) if s > 0 else (h >= sl):
            return dict(base, state="closed", t_out=m, exit=sl if s * (o - sl) > 0 else o, why="SL")
        if (h >= tg) if s > 0 else (l <= tg):
            return dict(base, state="closed", t_out=m, exit=tg, why="TARGET")
        if m >= sig["t"] + 60:
            return dict(base, state="closed", t_out=m, exit=c, why="TIME")
    return dict(base, state="open", last=bb[-1][4])
V.simulate = simulate

# ---------------- telegram ----------------
def api(method, timeout=20, **data):
    for k in range(3):
        try:
            r = requests.post(f"https://api.telegram.org/bot{P.TG_TOKEN}/{method}", json=data, timeout=timeout).json()
            if r.get("ok"):
                return r["result"]
            log(f"telegram {method}: {r.get('description')}")
            if r.get("error_code") in (400, 401, 403):
                return None
            time.sleep((r.get("parameters") or {}).get("retry_after", 2))
        except Exception as e:                      # never print the exception text: it contains the token URL
            log(f"telegram {method}: {type(e).__name__}")
            time.sleep(2)
    return None

def say(text, buttons=None):
    log("TG: " + text.replace("\n", " | "))
    kw = {"reply_markup": {"inline_keyboard": buttons}} if buttons else {}
    r = api("sendMessage", chat_id=P.TG_CHAT, text=text, **kw)
    return r["message_id"] if r else None

# ---------------- state (survives the 12:32 job change) ----------------
LOCK = threading.RLock()
S = {"day": "", "offset": 0, "tr": {}}
OBJ = {"o": None}

def save_state():
    os.makedirs("data", exist_ok=True)
    with open(STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, default=str)
    os.replace(STATE + ".tmp", STATE)

def load_state(day):
    S.update(day=day, offset=0, tr={})
    try:
        with open(STATE, encoding="utf-8") as f:
            x = json.load(f)
        if x.get("day") == day:
            S.update(x)
            for t in S["tr"].values():
                if t["o"].get("exp"):
                    t["o"]["exp"] = dt.date.fromisoformat(t["o"]["exp"])
            log(f"state: {len(S['tr'])} signals carried over")
    except FileNotFoundError:
        pass

def ltp(o):
    return P.opt_ltp(OBJ["o"], o["r"]) if o.get("r") else None

# ---------------- the button ----------------
TAG = [""]                                  # replay only: marks edited messages as TEST too
def edit(t, extra):
    if t.get("mid"):
        api("editMessageText", chat_id=P.TG_CHAT, message_id=t["mid"], text=TAG[0] + t["text"] + "\n\n" + extra)

def press(cq, price=ltp, clock=time.time):
    """one button press. Exactly one of taken / no / expired can ever be set for a signal."""
    def answer(msg, alert=True):
        api("answerCallbackQuery", callback_query_id=cq["id"], text=msg, show_alert=alert)
    if str(cq["from"]["id"]) != str(P.TG_CHAT):
        answer("இது உங்க bot இல்ல"); return
    act, day, iid = (cq.get("data", "") + "||").split("|")[:3]
    with LOCK:
        t = S["tr"].get(iid) if day == S["day"] else None
        if not t:
            answer("பழைய message, வேலை செய்யாது"); return
        if t["st"] == "taken":
            answer("ஏற்கனவே எடுத்தாச்சு"); return
        if t["st"] != "wait":
            answer("இந்த signal முடிஞ்சது"); return
        if clock() - t["ts"] > PRESS_SEC:
            t["st"] = "expired"; save_state(); answer("2 நிமிஷம் தாண்டிடுச்சு, எடுக்க வேண்டாம்"); edit(t, "⌛ நேரம் முடிஞ்சது"); return
        if act == "N":
            t["st"] = "no"; save_state(); answer("சரி, விட்டாச்சு", False); edit(t, "❌ வேண்டாம்னு விட்டாச்சு"); return
        if act != "Y":
            answer("?"); return
        px = price(t["o"])
        if not px:
            answer("விலை கிடைக்கல, மறுபடி அழுத்துங்க"); return
        ref = t["o"].get("px")
        if ref and px > ref * (1 + MAX_UP):
            answer(f"விலை ₹{ref:.0f} → ₹{px:.0f} ஏறிடுச்சு. இறங்கினா 2 நிமிஷத்துக்குள்ள மறுபடி அழுத்தலாம்"); return
        if t.get("sl_px") and px <= t["sl_px"]:
            answer(f"விலை ₹{px:.0f}, SL-ஐ தொட்டுடுச்சு. எடுக்க வேண்டாம்"); return
        if REAL and t.get("real"):
            if any(z["st"] in ("taken", "unsure", "sending") and not z["closed"] for z in S["tr"].values()):
                answer("ஒரு trade ஏற்கனவே open. அது முடிஞ்சதும் தான் அடுத்தது"); return
            t["st"] = "sending"; save_state(); answer("Dhan-க்கு அனுப்புறேன்…", False)       # set BEFORE sending: a restart can never send twice
            lim = px * 1.01; tgt = max(t.get("tg_px") or 0, lim * 1.05) if t.get("tg_px") else lim * 2
            t["tag"] = f"btn{S['day'][5:].replace('-', '')}{iid}"[:25]
            r = X.buy(t["o"]["r"]["token"], P.LOT, lim, min(t["sl_px"], px * 0.97), tgt, t["tag"]); t["filled"] = time.time()
            t["oid"] = r["oid"]
            if not r["ok"]:
                t["st"] = "unsure" if r["unsure"] else "rejected"; save_state()
                edit(t, f"⚠️ DHAN: order நிலை தெரியல ({r['why']}). Dhan app → Orders பாருங்க" if r["unsure"] else f"❌ DHAN: order ஆகல\nகாரணம்: {r['why']}"); return
            t.update(st="taken", fill=r["px"], fill_at=f"{P.now():%H:%M:%S}"); save_state()
            edit(t, f"✅ DHAN ORDER ஆச்சு\nEntry ₹{r['px']:.2f} | SL ₹{t['sl_px']:.0f} | Target " + (f"₹{t['tg_px']:.0f}" if t.get("tg_px") else "bot சொல்லும்") + f"\nOrder no: {r['oid']}"); return
        t.update(st="taken", fill=px, fill_at=f"{P.now():%H:%M:%S}"); save_state()
    answer("PAPER order ✅", False)
    tgt = f"₹{t['tg_px']:.0f}" if t.get("tg_px") else "bot சொல்லும்"
    edit(t, f"✅ PAPER ORDER (நிஜ order இல்ல)\nEntry ₹{px:.0f} | SL ₹{t.get('sl_px') or 0:.0f} | Target {tgt}")

def expire():
    with LOCK:
        for t in S["tr"].values():
            if t["st"] == "wait" and time.time() - t["ts"] > PRESS_SEC:
                t["st"] = "expired"; save_state(); edit(t, "⌛ நேரம் முடிஞ்சது")

STOP = threading.Event()
def listener():
    while not STOP.is_set():
        try:
            for u in poll() or []:
                S["offset"] = u["update_id"] + 1
                if u.get("callback_query"):
                    press(u["callback_query"])
            expire()
        except Exception as e:
            log("listener " + type(e).__name__); time.sleep(2)

def poll():
    r = requests.post(f"https://api.telegram.org/bot{P.TG_TOKEN}/getUpdates",
                      json={"offset": S["offset"], "timeout": 8, "allowed_updates": ["callback_query"]}, timeout=20).json()
    if not r.get("ok"):
        log(f"getUpdates: {r.get('description')}"); time.sleep(3)
    return r.get("result")

# ---------------- signals -> messages ----------------
MAX_PX = 450                                                                # 1 lot must fit the capital: never an option above this
DELTA = {200: .72, 150: .67, 100: .62, 50: .56, 0: .5, -50: .45, -100: .4}
def pick_option(it, day):
    """bot v2's strike; when it costs more than MAX_PX, the first strike nearer to NIFTY that does not"""
    bo, k, typ, d = B.option_for(it, day); o = dict(k=k, d=d)
    if not bo:
        return o
    exp = bo[0]; s = 1 if typ == "CE" else -1; depth0 = depth = (round(it["entry"] / 50) * 50 - k) * s
    for _ in range(7):
        if bo:
            o = dict(k=k, d=d, r={x: bo[1][x] for x in ("symbol", "token")}, exp=exp); o["px"] = ltp(o)
            if not o["px"] or o["px"] <= MAX_PX:
                return o
            depth -= max(1, int((o["px"] - MAX_PX) // 38)) * 50
        else:
            depth -= 50
        if depth < -100:
            break
        k = round(it["entry"] / 50) * 50 - s * depth; d = DELTA.get(depth, P.delta_for(depth, (exp - day).days))
        bo = P.find_option(k, typ, exp); time.sleep(0.4)
    log(f"no option under {MAX_PX} for {it['id']}"); o.pop("px", None)
    return o

# ---------------- short messages: what to buy, SL, when to sell, strategy name last ----------------
MARK = "💰" if REAL else "🆕" if AUTO else "📝"
def opt_name(it, o):
    return (f"{o['exp'].day} {o['exp']:%b} " if o.get("exp") else "") + f"{o['k']} {'CE' if it['side'] > 0 else 'PE'}"

def clock12(m):
    return f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d}"

def sell_when(it, t):
    if t.get("tg_px"):
        return f"Target: ₹{t['tg_px']:.0f}"
    if it["key"] in ("piv", "vwap"):
        return "விற்க: message வரும்"
    m = {"mid": min(it["t_in"] + 120, 900), "fc": 912, "exp": 915, "n3": 909}.get(it["key"], min(it["t_in"] + HOLD.get(it["key"], 400), 910))
    return f"விற்க: {clock12(m)} மணிக்கு"

def entry_text(it, o, t):
    return f"{MARK} BUY {opt_name(it, o)}\nவிலை: ₹{o['px']:.0f}\nSL: ₹{t['sl_px']:.0f}\n{sell_when(it, t)}\n{V.NAMES[it['key']]}"

def sl_text(it, o, px):
    return f"{MARK} {opt_name(it, o)}\nSL-ஐ ₹{px:.0f}-க்கு மாத்து\n{V.NAMES[it['key']]}"

def exit_text(it, o, fill, cur):
    if not cur:
        return f"{MARK} SELL {opt_name(it, o)}\nஇப்பவே வித்துடு\n{V.NAMES[it['key']]}"
    x = (cur - fill) * P.LOT - 300
    return f"{MARK} SELL {opt_name(it, o)} ₹{cur:.0f}\n{'லாபம்' if x >= 0 else 'நஷ்டம்'} {rs_txt(x)}\n{V.NAMES[it['key']]}"

def new_signal(it, day, m_now):
    o = pick_option(it, day); d = o["d"]
    t = dict(o=o, st="late", ts=0, key=it["key"], side=it["side"], closed=False, real=REAL)
    if o.get("px"):
        t["sl_px"] = max(o["px"] - d * abs(it["entry"] - it["sl"]), 1)
        tg = it.get("tg") or (it["entry"] + 1.5 * abs(it["entry"] - it["csl"]) if it["key"] == "cl" else None)     # cl: 1.5R (not known yet at the entry minute)
        if tg and it["key"] not in ("piv", "vwap"):
            t["tg_px"] = o["px"] + d * abs(tg - it["entry"])
    with LOCK:
        S["tr"][it["id"]] = t
        if it["t_in"] >= m_now - LATE_MIN and it["state"] != "closed" and o.get("px"):
            t["text"] = entry_text(it, o, t)
            if AUTO:
                t.update(st="taken", fill=o["px"], fill_at=f"{P.now():%H:%M:%S}", ts=time.time()); t["mid"] = say(t["text"]); save_state(); return
            t["ts"] = time.time(); t["st"] = "wait"; tag = f"|{S['day']}|{it['id']}"
            t["mid"] = say(t["text"], [[{"text": "✅ ENTRY எடு", "callback_data": "Y" + tag}, {"text": "❌ வேண்டாம்", "callback_data": "N" + tag}]])
        else:
            log(f"no button for {it['id']}: late or no option price")
        save_state()

def sl_to(t, px):
    if REAL and t.get("oid"):
        e = X.move_sl(t["oid"], px)
        if e:
            say(f"⚠️ DHAN-ல SL மாத்த முடியல ({e}). Dhan app-ல SL-ஐ ₹{px:.0f}-க்கு மாத்துங்க")

def follow(it, t):
    """SL moves and the exit. Messages only for the trades you pressed; the others are only logged."""
    o = t["o"]; mine = t["st"] == "taken"
    if REAL and mine and t.get("oid") and it["state"] != "closed" and time.time() - t.get("filled", 0) > 45:
        q, e = X.held(o["r"]["token"])
        if q == 0:                                   # Dhan's own SL / target leg finished it
            cur = ltp(o); t["closed"] = True; t["out"] = cur; save_state()
            say(f"{B._opt_line(it, dict(o, px=t['fill']))}\n⏹ DHAN-ல trade மூடியாச்சு (SL / target). விலை Dhan app-ல பாருங்க"); return
    if it["key"] == "pdh":
        r = it["t_raw"]
        for tag, mm in (("be", r["be_m"]), ("lk", r["lock_m"])):
            if mm and not t.get(tag) and (r["open"] or r["xm"] > mm):
                t[tag] = True
                if mine:
                    px = o["px"] if tag == "be" else o["px"] + o["d"] * r["R"]; sl_to(t, px); say(sl_text(it, o, px))
    elif it.get("moves") and it["state"] == "open":
        sl = it["moves"][-1][1]
        if abs(sl - t.get("last_sl", it["sl"])) >= B.TRAIL_STEP:
            t["last_sl"] = sl
            if mine:
                px = o["px"] + o["d"] * (sl - it["entry"]) * it["side"]; sl_to(t, px); say(sl_text(it, o, px))
    if it["state"] == "closed":
        cur = ltp(o)
        if REAL and t["st"] in ("taken", "unsure", "sending"):
            done, txt = X.sell_all(t.get("oid"), o["r"]["token"], P.LOT, cur or t.get("fill") or o["px"], "x" + t["tag"][:24], t["tag"])
            if not done:                             # stays open here: tried again next minute
                say(f"🚨 DHAN-ல விற்க முடியல ({txt}). உடனே Dhan app-ல நீங்களே EXIT பண்ணுங்க"); return
        with LOCK:                                   # a press and an exit can never cross
            t["closed"] = True; t["out"] = cur; mine = t["st"] == "taken"
            if t["st"] == "wait":
                t["st"] = "expired"; edit(t, "⌛ signal முடிஞ்சது")
        B.save(it, o, cur, S["day"])
        if mine:
            say(exit_text(it, o, t["fill"], cur))
            new = not os.path.exists(MYLOG)
            with open(MYLOG, "a", encoding="utf-8") as f:
                if new: f.write("date,setup,option,pressed_at,signal_price,fill,exit,reason,rs_before_cost\n")
                rs = round((cur - t["fill"]) * P.LOT) if cur else ""
                f.write(f"{S['day']},{V.NAMES[it['key']]},{o['r']['symbol']},{t['fill_at']},{o['px']},{t['fill']},{cur or ''},{it.get('why', '')},{rs}\n")
    save_state()

def rs_txt(x):
    if round(x) == 0:
        return "₹0"
    return f"{'+' if x >= 0 else '−'}₹{abs(x):,.0f}"

def summary():
    a = [(t["out"] - t["o"]["px"]) * P.LOT - 300 for t in S["tr"].values() if t.get("out") and t["o"].get("px")]
    m = [(t["out"] - t["fill"]) * P.LOT - 300 for t in S["tr"].values() if t["st"] == "taken" and t.get("out")]
    if AUTO:
        return f"🆕 இன்று: {len(a)} trade, {'லாபம்' if sum(a) >= 0 else 'நஷ்டம்'} {rs_txt(sum(a))}" if a else "🆕 இன்று trade இல்ல"
    return f"📊 {'REAL' if REAL else 'PAPER'} இன்று (₹300 செலவு கழிச்சு)\nநீங்க எடுத்தது: {len(m)} | {rs_txt(sum(m))}\nஎல்லா signal: {len(a)} | {rs_txt(sum(a))}"

def daily_rows(obj, today):
    end = P.now()
    rows = P.get_candles(obj, "NSE", P.NIFTY_TOKEN, "ONE_DAY", (end - dt.timedelta(days=60)).replace(hour=9, minute=15), end, tries=10)
    out = [(dt.datetime.fromisoformat(r[0]).astimezone(P.IST).date().isoformat(), *map(float, r[1:5])) for r in rows]
    return [r for r in out if r[0] < today]

def bars_now(obj):
    """today's 1-min candles; short retries when Angel's last candle is not there yet"""
    b = []
    for _ in range(3):
        b = B.today_1m(obj)
        if b and b[-1][0] >= P.mins(P.now()) - 1:
            break
        time.sleep(5)
    return b

def sleep_until(m):
    while P.mins(P.now()) < m:
        time.sleep(10)

def live():
    END = P1_END if PART == "p1" else P2_END         # cloud = the whole day in one run (Dhan Cloud)
    if P.mins(P.now()) >= END or P.now().weekday() > 4 and not os.environ.get("ANYDAY"):
        log("nothing to do now"); return
    if PART in ("p1", "cloud"):
        sleep_until(552)                             # 9:12: the live bot v2 loads its history at 9:05 - stay out of its way
    obj = OBJ["o"] = P.angel_login()
    today = P.now().date().isoformat(); day = P.now().date(); month = today[:7]
    load_state(today)
    hist = P.setup_days(obj); hist.pop(today, None); P.load_scrips()
    regime_pdh = E.regime_on(hist, sorted(hist), month)
    ctx, reg = B.build_ctx(obj, today)
    DAILY.clear(); DAILY.update(daily_facts(daily_rows(obj, today)))
    th = threading.Thread(target=(lambda: None) if AUTO else listener, daemon=True); th.start()
    if PART in ("p1", "cloud"):
        say(f"✅ Button bot ON ({day:%d %b}) - " + ("REAL, button அழுத்தினா Dhan-ல order போகும்" if REAL else "PAPER, நிஜ order போகாது") if not AUTO else f"🆕 ON ({day.day} {day:%b})")
    pdh, last3 = [], None
    try:
        while P.mins(P.now()) < END:
            try:
                m_now = P.mins(P.now())
                if m_now >= 556:
                    b = bars_now(OBJ["o"])
                    if not b and m_now >= 600:
                        if PART != "p2": say("🆕 Market leave")
                        return
                    if b:
                        last3, pdh = step(b, hist, today, month, regime_pdh, ctx, reg, last3, pdh, day, m_now)
            except Exception as e:
                log("ERROR " + repr(e)[:300])
                if any(w in repr(e).lower() for w in ("token", "session", "unauthor")):
                    try: OBJ["o"] = P.angel_login()
                    except Exception: log("relogin failed")
            t = P.now(); time.sleep(max(3, (72 - t.second) % 60 or 60))     # at :12 - bot v2 reads at :03
        while any(t["st"] == "wait" for t in S["tr"].values()):             # let an open button finish before the job change
            time.sleep(2)
        if PART in ("p2", "cloud"):
            say(summary())
    finally:
        STOP.set(); th.join(25); save_state()

def step(b, hist, today, month, regime_pdh, ctx, reg, last3, pdh, day, m_now):
    upto = b[-1][0] + 1
    b3 = [dict(m=g[0], o=g[1], h=g[2], l=g[3], c=g[4]) for g in V.agg(b, 3, upto)]
    if b3 and b3[-1]["m"] != last3:
        last3 = b3[-1]["m"]; days = dict(hist); days[today] = b3
        pdh = [x for x in E.run_month(days, sorted(days), month, live=True, regime=regime_pdh)[0] if x["D"] == today]
    items = B.book([dict(x) for x in pdh], b, upto, ctx, reg)
    for it in items:
        if it["skip"]:
            continue
        if it["id"] not in S["tr"]:
            new_signal(it, day, m_now)
        t = S["tr"][it["id"]]
        if not t["closed"]:
            follow(it, t)
    log(f"{P.hhmm(upto)} | " + (", ".join(f"{x['key']}:{x['state']}{'(skip)' if x['skip'] else ''}" for x in items) or "-"))
    return last3, pdh

def button_test():
    """needs only Telegram: sends one sample signal; press it and see what comes back"""
    load_state(P.now().date().isoformat()); iid = f"test{int(time.time())}"
    t = dict(o=dict(px=318.0), st="wait", ts=time.time(), key="pdh", side=-1, closed=False, sl_px=285.0, tg_px=415.0,
             text="🧪 TEST - மாதிரி message\n📘 PDH BOT\n✅ BUY PE NOW - 1 LOT\nNIFTY 25700 PE\nPrice: ₹318\nSL: ₹285  |  Target: ₹415")
    S["tr"][iid] = t; tag = f"|{S['day']}|{iid}"
    t["mid"] = say(t["text"], [[{"text": "✅ ENTRY எடு", "callback_data": "Y" + tag}, {"text": "❌ வேண்டாம்", "callback_data": "N" + tag}]])
    if not t["mid"]:
        raise SystemExit("Telegram message not sent - check TELEGRAM_TOKEN / TELEGRAM_CHAT_ID")
    while t["st"] == "wait":
        for u in poll() or []:
            S["offset"] = u["update_id"] + 1
            if u.get("callback_query"):
                press(u["callback_query"], price=lambda o: 319.0)
        expire()
    poll()                                           # confirm the last update to Telegram
    log("result: " + t["st"])
    api("sendMessage", chat_id=P.TG_CHAT, text=f"Dhan Cloud-ல TELEGRAM_CHAT_ID-க்கு இந்த number போடுங்க:\n{P.TG_CHAT}")       # not logged

def replay():
    """TEST: one finished day, minute by minute, through the same code as live(), with Angel's real 1-min candles and real option prices.
    Only the clock is changed. A button waits 60 real seconds."""
    global PRESS_SEC
    PRESS_SEC = 60
    D = os.environ.get("DAY", "").strip() or P.now().date().isoformat(); d0 = dt.date.fromisoformat(D); clk = [555]
    fake = lambda: dt.datetime(d0.year, d0.month, d0.day, clk[0] // 60, clk[0] % 60, 5, tzinfo=P.IST)
    obj = OBJ["o"] = P.angel_login()
    P.now = B.now = fake; month = D[:7]
    clk[0] = 930; full = [(x["m"], x["o"], x["h"], x["l"], x["c"]) for x in P.today_bars_1m(obj, tries=10)]; clk[0] = 552
    if len(full) < 300:
        say(f"🧪 {D}: market data இல்ல ({len(full)} நிமிஷம்)"); return
    P.opt_ltp = lambda o, r: P.opt_price_on(o, r, D, clk[0])
    ne = P.nearest_expiry                          # the list of contracts drops a finished expiry: weekly expiry = Tuesday
    P.nearest_expiry = lambda ref=None, name="NIFTY": d0 if (ref or d0) == d0 and d0.weekday() == 1 else ne(ref, name)
    load_state(D); S["tr"] = {}
    hist = P.setup_days(obj); hist.pop(D, None); P.load_scrips()
    regime_pdh = E.regime_on(hist, sorted(hist), month); ctx, reg = B.build_ctx(obj, D)
    rows = daily_rows(obj, D); DAILY.clear(); DAILY.update(daily_facts(rows))
    log(f"replay {D}: {len(full)} candles, {len(hist)} old days, daily rows {len(rows)} last {rows[-1][0] if rows else None}, facts {DAILY}")
    head = f"🧪 TEST {d0.day} {d0:%b}"; say0 = say; TAG[0] = head
    globals()["say"] = lambda text, buttons=None: say0(head + f", {clock12(clk[0])}\n" + text, buttons)
    if not AUTO:
        say("Button வந்தா 60 வினாடிக்குள்ள அழுத்துங்க.")
    last3, pdh = None, []
    for m in range(556, P2_END + 1):
        clk[0] = m
        last3, pdh = step([x for x in full if x[0] < m], hist, D, month, regime_pdh, ctx, reg, last3, pdh, d0, m)
        while any(t["st"] == "wait" for t in S["tr"].values()):
            for u in poll() or []:
                S["offset"] = u["update_id"] + 1
                if u.get("callback_query"):
                    press(u["callback_query"])
            expire()
    say(summary())

def dhan_test():
    """Dhan Cloud: does a press really reach Dhan? One lot at a price that will not fill (₹0.50 = ₹33 at the very most), then cancelled."""
    load_state(P.now().date().isoformat()); bal, e = X.balance()
    if e:
        say(f"❌ Dhan connect ஆகல: {e}"); return
    k = int(os.environ.get("TEST_STRIKE") or 26000); c = X.contract(k, "CE", P.now().date() + dt.timedelta(days=4))
    if not c:
        say("❌ Dhan list-ல contract இல்ல"); return
    sec, lot, exp = c; iid = f"dt{int(time.time())}"; tag = f"|{S['day']}|{iid}"
    t = dict(o=dict(px=0.5), st="wait", ts=time.time(), key="test", side=1, closed=False,
             text=f"🧪 DHAN TEST\n✅ Dhan connect ஆச்சு. Balance ₹{bal:,.0f}\nNIFTY {exp:%d%b} {k} CE, {lot} qty, ₹0.50\nஇந்த விலைக்கு trade ஆகாது. அழுத்தினா Dhan-க்கு உண்மையான order போகும், 20 வினாடில நானே cancel பண்ணுவேன்.")
    S["tr"][iid] = t
    t["mid"] = say(t["text"], [[{"text": "✅ TEST ORDER அனுப்பு", "callback_data": "Y" + tag}, {"text": "❌ வேண்டாம்", "callback_data": "N" + tag}]])
    act = None
    while t["st"] == "wait" and not act:
        for u in poll() or []:
            S["offset"] = u["update_id"] + 1; q = u.get("callback_query")
            if q and q.get("data", "")[1:] == tag and str(q["from"]["id"]) == str(P.TG_CHAT):
                act = q["data"][0]; api("answerCallbackQuery", callback_query_id=q["id"], text="சரி")
        if not act: expire()
    poll()
    if act != "Y":
        if act: edit(t, "❌ விட்டாச்சு")
        return
    if not X.LIVE:
        edit(t, "DHAN_LIVE = YES இல்ல, அதனால order அனுப்பல"); return
    r = X.buy(sec, lot, 0.5, 0.1, 5.0, iid, wait=20)
    if r["ok"]:
        edit(t, f"⚠️ trade ஆயிடுச்சு ₹{r['px']}. Dhan app-ல EXIT பண்ணுங்க. Order no: {r['oid']}")
    elif r["oid"] and "cancel" in r["why"]:
        edit(t, f"✅ வெற்றி: button → Dhan வேலை செய்யுது\nOrder no: {r['oid']}\nDhan app → Orders-ல CANCELLED-னு இருக்கும்")
    else:
        edit(t, f"Dhan பதில்: {r['why']}\n(button Dhan வரைக்கும் போச்சு, Dhan order-ஐ ஏத்துக்கல)" if not r["unsure"] else f"⚠️ நிலை தெரியல: {r['why']}. Dhan app → Orders பாருங்க")
    log("dhan test: " + str({k: v for k, v in r.items()}))

def tell_chat_id():
    """TELEGRAM_CHAT_ID not set yet: replies to the last person who wrote to the new bot with their id (never logged)"""
    r = requests.post(f"https://api.telegram.org/bot{P.TG_TOKEN}/getUpdates", json={"timeout": 60}, timeout=80).json()
    m = [u["message"] for u in r.get("result", []) if u.get("message")]
    if not m:
        raise SystemExit("Write 'hi' to the new bot in Telegram, then run again")
    c = m[-1]["chat"]["id"]
    api("sendMessage", chat_id=c, text=f"TELEGRAM_CHAT_ID secret-ல இதை போடுங்க:\n{c}")
    log("chat id sent in Telegram")

if __name__ == "__main__":
    if not P.TG_TOKEN:
        raise SystemExit("TELEGRAM_TOKEN missing")
    if not P.TG_CHAT:
        if PART == "button":
            tell_chat_id(); sys.exit(0)
        raise SystemExit("TELEGRAM_CHAT_ID missing")
    {"button": button_test, "replay": replay, "dhantest": dhan_test}.get(PART, live)()
