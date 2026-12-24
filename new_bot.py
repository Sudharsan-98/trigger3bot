# NIFTY new-strategy bot: messages (🆕) + dashboard. It never places orders.
# Strategy = the 7 setups of bot v2 + changes 1-6 + 4 new setups (23 Dec 2026) below. bot_v2.py, v2_engine.py, pdh_engine.py
# are not changed: the changes are applied here, in memory only.
import os, json, time, base64, inspect, contextlib, datetime as dt
import requests
import pdh_bot as P
import pdh_engine as E
import v2_engine as V
import bot_v2 as B
import dash as D0
import ready

PART = os.environ.get("PART", "p1")        # p1 = morning job, p2 = afternoon job, all = whole day, replay = one past day
LATE_MIN = 3                               # after a restart: signals older than this get no message
P1_END, P2_END = 752, 920                  # 12:32 / 15:20
STATE = os.path.join("data", "state.json")
OLD_LOG = B.LOG                            # the live bot's own trade log (read only)
B.LOG = os.path.join("data", "new_signals.csv")
log = P.log

# ---------------- final strategy (22 Dec 2026): changes on top of bot v2 ----------------
V.MAX_OPEN = int(os.environ.get("MAX_OPEN") or 1)                           # 1. one trade at a time (capital)
V.OVL["pdh"]["sl"] = 0.2                                                    # 5. PDH stop max 0.2 ATR (was 0.3)
V.MONTH_STOP_PER_LOT = 8000                                                 # 6. month stop -8,000 (was -6,000)
_cl0, _sig0, _sim0, _book0 = V._close_loc, V.signals, V.simulate, B.book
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

def say(text):
    log("TG: " + text.replace("\n", " | "))
    api("sendMessage", chat_id=P.TG_CHAT, text=text)

# ---------------- state (survives the 12:32 job change) ----------------
S = {"day": "", "tr": {}, "rd": {}, "dec": {}}                              # dec: BUY / SKIP decisions of the day (bot_v2.decide)
OBJ = {"o": None}

def save_state():
    os.makedirs("data", exist_ok=True)
    with open(STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, default=str)
    os.replace(STATE + ".tmp", STATE)

def load_state(day):
    S.update(day=day, tr={}, rd={}, dec={})
    try:
        with open(STATE, encoding="utf-8") as f:
            x = json.load(f)
        if x.get("day") == day:
            S.update(x)
            for t in list(S["tr"].values()) + list(S["rd"].values()):
                if t["o"].get("exp"):
                    t["o"]["exp"] = dt.date.fromisoformat(t["o"]["exp"])
            log(f"state: {len(S['tr'])} signals carried over")
    except FileNotFoundError:
        pass

def ltp(o):
    return P.opt_ltp(OBJ["o"], o["r"]) if o.get("r") else None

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
MARK = "🆕"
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
    o = prepared(it) or pick_option(it, day); d = o["d"]
    t = dict(o=o, st="late", key=it["key"], side=it["side"], closed=False, t_in=it["t_in"])
    if o.get("px"):
        t["sl_px"] = max(o["px"] - d * abs(it["entry"] - it["sl"]), 1)
        tg = it.get("tg") or (it["entry"] + 1.5 * abs(it["entry"] - it["csl"]) if it["key"] == "cl" else None)     # cl: 1.5R (not known yet at the entry minute)
        if tg and it["key"] not in ("piv", "vwap"):
            t["tg_px"] = o["px"] + d * abs(tg - it["entry"])
    S["tr"][it["id"]] = t
    if it["t_in"] >= m_now - LATE_MIN and it["state"] != "closed" and o.get("px"):
        t["st"] = "sent"; say(entry_text(it, o, t))
    else:
        log(f"no message for {it['id']}: late or no option price")
    save_state()

def follow(it, t):
    """SL moves and the exit. Messages only for entries that were sent; the others are only logged."""
    o = t["o"]; mine = t["st"] == "sent"
    if it["key"] == "pdh":
        r = it["t_raw"]
        for tag, mm in (("be", r["be_m"]), ("lk", r["lock_m"])):
            if mm and not t.get(tag) and (r["open"] or r["xm"] > mm):
                t[tag] = True
                if mine:
                    px = o["px"] if tag == "be" else o["px"] + o["d"] * r["R"]; t["sl_now"] = px; say(sl_text(it, o, px))
    elif it.get("moves") and it["state"] == "open":
        sl = it["moves"][-1][1]
        if abs(sl - t.get("last_sl", it["sl"])) >= B.TRAIL_STEP:
            t["last_sl"] = sl
            if mine:
                px = o["px"] + o["d"] * (sl - it["entry"]) * it["side"]; t["sl_now"] = px; say(sl_text(it, o, px))
    if it["state"] == "closed":
        cur = ltp(o)
        t["closed"] = True; t["out"] = cur; t["why"] = it.get("why", ""); t["t_out"] = it.get("t_out")
        B.save(it, o, cur, S["day"])
        if mine:
            say(exit_text(it, o, o["px"], cur))
    save_state()

def rs_txt(x):
    if round(x) == 0:
        return "₹0"
    return f"{'+' if x >= 0 else '−'}₹{abs(x):,.0f}"

def summary():
    a = [(t["out"] - t["o"]["px"]) * P.LOT - 300 for t in S["tr"].values() if t.get("out") and t["o"].get("px")]
    return f"🆕 இன்று: {len(a)} trade, {'லாபம்' if sum(a) >= 0 else 'நஷ்டம்'} {rs_txt(sum(a))}" if a else "🆕 இன்று trade இல்ல"

# ---------------- dashboard: READY / ENTRY / SKIP / WAIT ----------------
OLD7 = ("pdh", "fc", "cl", "piv", "mid", "vwap", "exp")                     # the live bot's setups: judged with ITS rules
NEW6 = ("morn", "quiet", "uturn", "gapc", "burst", "n3")                    # 🆕, judged with the rules of this file
WIN = dict(D0.WIN, morn=(585, 585), quiet=(556, 780), uturn=(735, 735), gapc=(620, 830), burst=(620, 780), n3=(556, 780))
REACH = 20                                                                  # points NIFTY may move in the looked-ahead 15 minutes
GONE = 3                                                                    # minutes without a chance -> ENTRY SKIP
base_key = lambda k: "gapc" if k == "gapp" else k

@contextlib.contextmanager
def live_bot_rules():
    """inside: bot v2 exactly as the live bot runs it"""
    keep = V._close_loc, V.signals, V.simulate, V.sl_limit, V.OVL["pdh"]["sl"], V.MONTH_STOP_PER_LOT, B.book, B.LOG
    V._close_loc, V.signals, V.simulate, V.sl_limit, V.OVL["pdh"]["sl"], V.MONTH_STOP_PER_LOT, B.book, B.LOG = _cl0, _sig0, _sim0, _lim0, 0.3, 6000, _book0, OLD_LOG
    try:
        yield
    finally:
        V._close_loc, V.signals, V.simulate, V.sl_limit, V.OVL["pdh"]["sl"], V.MONTH_STOP_PER_LOT, B.book, B.LOG = keep

def prepared(it):
    """the option already shown as READY for this setup, with its price now (so message and dashboard name the same strike)"""
    r = S["rd"].get(f"{base_key(it['key'])}{it['side']}")
    if not r or not r["o"].get("r") or abs(r["at"] - it["entry"]) > 75:
        return None
    o = dict(r["o"]); o["px"] = ltp(o)
    return o if o["px"] and o["px"] <= MAX_PX else None

def watch(b, ctx, reg, day, pdh_of, dec_old=None):
    """one minute of the READY board. Returns (items by the live bot's rules, items by the new rules)"""
    upto = b[-1][0] + 1; rd = S["rd"]; now_pdh = pdh_of(b); res = []
    for keys, rules, dec in ((OLD7, live_bot_rules, dec_old), (NEW6, contextlib.nullcontext, S["dec"])):
        with rules():
            items = B.book([dict(t) for t in now_pdh], b, upto, ctx, reg, dec)
            got = ready.coming(b, ctx, reg, pdh_of, {x["id"] for x in items if not x["skip"]}, REACH)
        res.append(items)
        for (key, side), it in got.items():
            if key not in keys:
                continue
            k = f"{key}{side}"; r = rd.get(k)
            if not r or r["st"] != "ready":
                r = rd[k] = dict(key=key, side=side, st="ready", since=upto, at=0, o={})
            r["last"] = upto; r["lvl"] = round(it["entry"])
            if abs(r["at"] - it["entry"]) > 60 or not r["o"].get("px"):
                r["o"] = pick_option(it, day); r["at"] = it["entry"]
            else:
                r["o"]["px"] = ltp(r["o"]) or r["o"]["px"]
        for it in items:
            k = f"{base_key(it['key'])}{it['side']}"
            if base_key(it["key"]) not in keys or it["skip"] or it["t_in"] < upto - 1:
                continue
            r = rd.get(k)
            if r and r["st"] == "ready":
                r.update(st="entry", when=upto)
                if r["o"].get("r"): r["o"]["px"] = ltp(r["o"]) or r["o"].get("px")
            elif not r or r["st"] == "skip" or upto - r["when"] > 1:             # came without a warning (a sudden candle)
                t = S["tr"].get(it["id"]); o = dict(t["o"]) if t and base_key(it["key"]) in NEW6 else pick_option(it, day)
                rd[k] = dict(key=base_key(it["key"]), side=it["side"], st="entry", since=upto, when=upto, at=it["entry"], lvl=round(it["entry"]), o=o)
    for r in rd.values():
        if r["st"] == "ready" and upto - r["last"] >= GONE:
            r.update(st="skip", when=upto)
    return res

def possible(key, b, ctx):
    """False = this setup cannot come today any more"""
    a, q, d = ctx["atr"], OLD, DAILY; o = b[0][1]; ph, pl, pc = ctx["prev"]; m = b[-1][0] + 1
    if key == "exp":
        return bool(ctx["expiry"])
    if key == "cl":
        return not 0.15 < (pc - pl) / max(ph - pl, 1) < 0.85
    if key == "fc":
        f = [x for x in b if x[0] < 570]
        return (o - pc) / (o / 25000) >= -30 and (m < 570 or max(x[2] for x in f) - min(x[3] for x in f) <= 0.3 * a)
    if key == "n3":
        if not d: return False
        t, g = d["pc"] - d["po"], o - d["pc"]
        return d["pc"] < d["m20"] and t > .3 * d["adr"] and g > .1 * d["adr"] or d["pc"] > d["m20"] and t < -.3 * d["adr"] and g < -.1 * d["adr"]
    if key in ("morn", "quiet", "uturn", "gapc"):
        if not q: return False
        pos = (q["c1"] - q["lo"]) / max(q["hi"] - q["lo"], 1) - .5; s = 1 if pos > .2 else -1 if pos < -.2 else 0
        if key == "quiet": return bool(s) and q["hi"] - q["lo"] < .7 * a
        if key == "morn": return bool(s) and s * q["oc10"] < -.28 * a
        if key == "gapc": return abs(o - q["c1"]) > .7 * a
        return any(z * (o - q["c5"]) < -a and z * (q["c1"] - q["avg"]) < -.1 * a for z in (1, -1))
    return True

def board(b, ctx, res, old):
    """the JSON the page shows"""
    t = P.now(); upto = b[-1][0] + 1; last = b[-1][4]; pc = ctx["prev"][2]; rd = S["rd"]; alerts, setups = [], []
    for r in rd.values():
        ago = upto - r.get("when", upto)
        if r["st"] == "ready" or r["st"] == "skip" and ago < 10 or r["st"] == "entry" and ago < 5:
            alerts.append(dict(st=r["st"], name=V.NAMES[r["key"]], new=r["key"] in NEW6, opt=opt_name(r, r["o"]) if r["o"].get("k") else "",
                               px=round(r["o"]["px"]) if r["o"].get("px") else None, side="CE" if r["side"] > 0 else "PE", lvl=r["lvl"], since=clock12(r["since"])))
    alerts.sort(key=lambda x: (("entry", "ready", "skip").index(x["st"]), x["new"], abs(x["lvl"] - last)))
    for keys, items in ((OLD7, res[0]), (NEW6, res[1])):
        took = [x for x in items if not x["skip"]]
        loss = sum(x["state"] == "closed" and V.model_pnl(x.get("pts", 0), x["t_out"] - x["t_in"], 1) < 0 for x in took)
        # only the first of Pivot Retest / Midday per day counts, and VWAP Reclaim only when nothing came before it (skipped signals count too)
        came = {x["key"] for x in items}
        blocked = ({"piv", "mid", "vwap"} if came & {"piv", "mid"} else {"vwap"} if came & {"fc", "cl", "pdh"} else set()) | (came & {"fc", "cl", "exp"})
        for key in keys:
            a, z = WIN[key]; z = min(z, V.LATE); mine = [x for x in took if base_key(x["key"]) == key]
            rs_ = [r for r in rd.values() if r["key"] == key]; sk = [r for r in rs_ if r["st"] == "skip"]
            if any(r["st"] == "ready" for r in rs_): st, tx = "ready", "ரெடியா இருங்க"
            elif mine and mine[-1]["state"] != "closed": st, tx = "open", "ENTRY"
            elif mine: st, tx = "done", "முடிஞ்சது"
            elif upto > z or not possible(key, b, ctx) or key in blocked or len(took) >= V.MAX_TRADES or loss > 1 or loss == 1 and key not in ("pdh", "gapc"):
                st, tx = ("skip", "SKIP") if sk else ("na", "இன்னைக்கு வராது")
            elif sk and upto - max(r["when"] for r in sk) < 30: st, tx = "skip", "SKIP"
            else: st, tx = "wait", "WAIT" if upto >= a else f"WAIT ({clock12(a)} முதல்)"
            setups.append(dict(name=V.NAMES[key], new=key in NEW6, state=st, text=tx))
    op, cl, day_new = [], [], None
    for x in S["tr"].values():
        o = x["o"]
        if base_key(x["key"]) not in NEW6 or not o.get("px"):
            continue
        row = dict(new=True, setup=V.NAMES[x["key"]], option=opt_name(x, o), side="CE" if x["side"] > 0 else "PE", t_in=clock12(x["t_in"]), entry=round(o["px"]))
        if x["closed"]:
            if x.get("out"):
                row.update(exit=round(x["out"]), rs=round((x["out"] - o["px"]) * P.LOT - 300)); day_new = (day_new or 0) + row["rs"]
            cl.append(row)
        else:
            px = ltp(o); row.update(sl=round(x.get("sl_now") or x["sl_px"]), now=round(px) if px else None, rs=round((px - o["px"]) * P.LOT - 300) if px else None); op.append(row)
    if old and old.get("date") == t.strftime("%d %b %Y"):
        op = old.get("open", []) + op; cl = old.get("closed", []) + cl
    return dict(updated=t.strftime("%Y-%m-%d %H:%M"), date=t.strftime("%d %b %Y"), nifty=dict(last=last, chg=round(last - pc, 1), pct=round((last - pc) / pc * 100, 2)),
                over=upto >= V.LATE, alerts=alerts, setups=setups, open=op, closed=cl, day_old=(old or {}).get("day_rs") if old and old.get("date") == t.strftime("%d %b %Y") else None, day_new=day_new)

GH = f"https://api.github.com/repos/{D0.REPO}/contents/"
def old_status():
    """status.json of the live bot (its open and closed trades)"""
    try:
        r = requests.get(GH + "status.json", params={"ref": D0.BRANCH}, headers={"Authorization": f"Bearer {D0.TOKEN}", "Accept": "application/vnd.github.raw+json"}, timeout=10)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None

SHA = [None]
def push(data):
    """dash.json on the branch dash-new (an own branch: never in the way of the live bot's status.json)"""
    h = {"Authorization": f"Bearer {D0.TOKEN}", "Accept": "application/vnd.github+json"}
    p = dict(message="dash", branch="dash-new", content=base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode())
    for _ in range(2):
        if SHA[0] is None:
            r = requests.get(GH + "dash.json", headers=h, params={"ref": "dash-new"}, timeout=10); SHA[0] = r.json().get("sha") if r.status_code == 200 else ""
        r = requests.put(GH + "dash.json", headers=h, json=dict(p, **({"sha": SHA[0]} if SHA[0] else {})), timeout=10)
        if r.status_code in (200, 201):
            SHA[0] = r.json()["content"]["sha"]; return
        SHA[0] = None
    log(f"dashboard push: {r.status_code}")

def dashboard(b, hist, today, month, regime_pdh, ctx, reg, day):
    """never in the way of the messages: any problem here is only logged"""
    try:
        days = dict(hist); dl = sorted([*hist, today])
        def pdh_of(x):
            days[today] = [dict(m=g[0], o=g[1], h=g[2], l=g[3], c=g[4]) for g in V.agg(x, 3, x[-1][0] + 1)]
            return [y for y in E.run_month(days, dl, month, live=True, regime=regime_pdh)[0] if y["D"] == today] if days[today] else []
        old = old_status() if D0.TOKEN else None
        dec_old = D0.fix_dec(old.get("dec") or {}) if old and old.get("updated", "")[:10] == today else None
        res = watch(b, ctx, reg, day, pdh_of, dec_old); save_state()
        if D0.TOKEN:
            push(board(b, ctx, res, old))
    except Exception as e:
        log("dashboard " + repr(e)[:200])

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
    END = P1_END if PART == "p1" else P2_END
    if P.mins(P.now()) >= END or P.now().weekday() > 4 and not os.environ.get("ANYDAY"):
        log("nothing to do now"); return
    if PART in ("p1", "all"):
        sleep_until(552)                             # 9:12: the live bot v2 loads its history at 9:05 - stay out of its way
    obj = OBJ["o"] = P.angel_login()
    today = P.now().date().isoformat(); day = P.now().date(); month = today[:7]
    load_state(today)
    hist = P.setup_days(obj); hist.pop(today, None); P.load_scrips()
    regime_pdh = E.regime_on(hist, sorted(hist), month)
    ctx, reg = B.build_ctx(obj, today)
    DAILY.clear(); DAILY.update(daily_facts(daily_rows(obj, today)))
    if PART in ("p1", "all"):
        say(f"🆕 ON ({day.day} {day:%b})")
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
                        dashboard(b, hist, today, month, regime_pdh, ctx, reg, day)
            except Exception as e:
                log("ERROR " + repr(e)[:300])
                if any(w in repr(e).lower() for w in ("token", "session", "unauthor")):
                    try: OBJ["o"] = P.angel_login()
                    except Exception: log("relogin failed")
            t = P.now(); time.sleep(max(3, (72 - t.second) % 60 or 60))     # at :12 - bot v2 reads at :03
        if PART in ("p2", "all"):
            say(summary())
    finally:
        save_state()

def step(b, hist, today, month, regime_pdh, ctx, reg, last3, pdh, day, m_now):
    upto = b[-1][0] + 1
    b3 = [dict(m=g[0], o=g[1], h=g[2], l=g[3], c=g[4]) for g in V.agg(b, 3, upto)]
    if b3 and b3[-1]["m"] != last3:
        last3 = b3[-1]["m"]; days = dict(hist); days[today] = b3
        pdh = [x for x in E.run_month(days, sorted(days), month, live=True, regime=regime_pdh)[0] if x["D"] == today]
    items = B.book([dict(x) for x in pdh], b, upto, ctx, reg, S["dec"])
    for it in items:
        if it["skip"]:
            if it["state"] != "pending":
                B.decide(S["dec"], it, upto)
            continue
        B.decide(S["dec"], it, upto)
        if it["id"] not in S["tr"]:
            new_signal(it, day, m_now)
        t = S["tr"][it["id"]]
        if not t["closed"]:
            follow(it, t)
    log(f"{P.hhmm(upto)} | " + (", ".join(f"{x['key']}:{x['state']}{'(skip)' if x['skip'] else ''}" for x in items) or "-"))
    return last3, pdh

def replay():
    """TEST: one finished day, minute by minute, through the same code as live(), with Angel's real 1-min candles and real option prices.
    Only the clock is changed. The dashboard is not touched."""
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
    load_state(D); S.update(tr={}, rd={}, dec={})
    hist = P.setup_days(obj); hist.pop(D, None); P.load_scrips()
    regime_pdh = E.regime_on(hist, sorted(hist), month); ctx, reg = B.build_ctx(obj, D)
    rows = daily_rows(obj, D); DAILY.clear(); DAILY.update(daily_facts(rows))
    log(f"replay {D}: {len(full)} candles, {len(hist)} old days, daily rows {len(rows)} last {rows[-1][0] if rows else None}, facts {DAILY}")
    head = f"🧪 TEST {d0.day} {d0:%b}"; say0 = say
    globals()["say"] = lambda text: say0(head + f", {clock12(clk[0])}\n" + text)
    last3, pdh = None, []
    for m in range(556, P2_END + 1):
        clk[0] = m
        last3, pdh = step([x for x in full if x[0] < m], hist, D, month, regime_pdh, ctx, reg, last3, pdh, d0, m)
    say(summary())

if __name__ == "__main__":
    if not P.TG_TOKEN or not P.TG_CHAT:
        raise SystemExit("TELEGRAM_TOKEN / TELEGRAM_CHAT_ID missing")
    (replay if PART == "replay" else live)()
