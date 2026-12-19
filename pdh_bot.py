# PDH/PDL live signal bot (NIFTY 50) -> Telegram.  Does NOT place orders.
# Strategy logic: pdh_engine.py (same code as the 2023-2026 backtest) + fc_engine.py (first-candle retest on NIFTY + BANKNIFTY, separate messages).
# Data: Angel One SmartAPI 3-min candles.  Option: nearest expiry, ITM depth by days to expiry, 1 lot = 65.
import os, sys, time, json, datetime as dt
import requests, pyotp
import pdh_engine as E
import fc_engine as FC

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NIFTY_TOKEN, NIFTY_SYM = "99926000", "Nifty 50"
LOT = 65
# v8e+: strike depth by calendar days to the chosen expiry (Tue expiry, expiry >= 4 days away): delta ~0.75 kept steady,
# and liquid (not too deep). Mon (8 days) 350, Tue/Wed (6-7) 300, Thu/Fri (4-5) 250 ITM.
def itm_depth(dte):
    return 350 if dte >= 8 else 300 if dte >= 6 else 250
# approx option move per 1 NIFTY point (only for the option SL / target price lines)
def delta_for(depth, dte):
    return 0.85 if dte <= 1 else {250: 0.75, 300: 0.77, 350: 0.8}.get(depth, 0.77)
HIST_DAYS = 420      # ~13 months of 3-min history: needed for the 12-month adaptive rule

def env(k):
    return os.environ.get(k, "").strip()
API_KEY, CLIENT, PIN, TOTP = env("API_KEY"), env("CLIENT_ID"), env("PIN"), env("TOTP_SECRET")
TG_TOKEN, TG_CHAT = env("TELEGRAM_TOKEN"), env("TELEGRAM_CHAT_ID")
MODE = env("TEST").lower() or "no"
SCHED = env("SCHED")
if SCHED:                          # scheduled run: part 1 morning, part 2 afternoon (GitHub 6h job limit)
    MODE = "p2" if SCHED.startswith("5 7") else "p1"
RESP_START = 760 if MODE == "p2" else 0          # p2 announces only events from 12:40
END_MIN = 760 if MODE == "p1" else 920           # p1 stops 12:40, others 15:20

def now():
    return dt.datetime.now(IST)

def mins(t):
    return t.hour * 60 + t.minute

def hhmm(m):
    return f"{m // 60}:{m % 60:02d}"

def log(msg):
    print(f"{now():%H:%M:%S}  {msg}", flush=True)

# ---------------- telegram ----------------
def chat_id():
    global TG_CHAT
    if not TG_CHAT:
        try:
            r = requests.get(f"https://api.telegram.org/bot{TG_TOKEN}/getUpdates", timeout=20).json()
            for u in reversed(r.get("result", [])):
                m = u.get("message") or u.get("channel_post")
                if m:
                    TG_CHAT = str(m["chat"]["id"]); break
        except Exception as e:
            log(f"chat id error {e}")
    return TG_CHAT

def tg(msg):
    log("TG: " + msg.replace("\n", " | "))
    for _ in range(3):
        try:
            r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                              data={"chat_id": chat_id(), "text": msg}, timeout=20)
            if r.ok:
                return
            log("telegram not ok " + r.text[:200])
        except Exception as e:
            log(f"telegram error {e}")
        time.sleep(3)

# ---------------- angel ----------------
def angel_login():
    from SmartApi import SmartConnect
    last = None
    for k in range(8):
        try:
            obj = SmartConnect(api_key=API_KEY)
            d = obj.generateSession(CLIENT, PIN, pyotp.TOTP(TOTP).now())
            if d and d.get("status"):
                return obj
            last = d
        except Exception as e:
            last = repr(e)[:200]
        log(f"login retry {k + 1}: {last}")
        time.sleep(20)
    raise RuntimeError(f"Angel login failed: {last}")

def get_candles(obj, exch, token, interval, start, end, tries=5, wait=None):
    p = {"exchange": exch, "symboltoken": token, "interval": interval,
         "fromdate": start.strftime("%Y-%m-%d %H:%M"), "todate": end.strftime("%Y-%m-%d %H:%M")}
    last = None
    for k in range(tries):
        try:
            r = obj.getCandleData(p)
            if r and r.get("status"):
                return r.get("data") or []
            last = r
        except Exception as e:
            last = repr(e)[:200]
        log(f"candle retry {k + 1}: {last}")
        time.sleep(wait if wait is not None else min(60, 5 + 5 * k))
    raise RuntimeError(f"candle fetch failed: {last}")

def to_bars(rows):
    """Angel rows -> {date: [bars]} with m = bar start minute"""
    days = {}
    for t, o, h, l, c, *_ in rows:
        ts = dt.datetime.fromisoformat(t).astimezone(IST)
        m = mins(ts)
        if m < 555 or m > 927:
            continue
        days.setdefault(ts.date().isoformat(), {})[m] = dict(o=float(o), h=float(h), l=float(l), c=float(c), m=m)
    return {d: [v[m] for m in sorted(v)] for d, v in days.items()}

def history(obj, cal_days):
    """3-min NIFTY bars for the last cal_days calendar days (before today)."""
    end = now().replace(hour=15, minute=30) - dt.timedelta(days=1)
    start = end - dt.timedelta(days=cal_days)
    rows = []
    cur = start
    while cur < end:
        nxt = min(cur + dt.timedelta(days=25), end)
        rows += get_candles(obj, "NSE", NIFTY_TOKEN, "THREE_MINUTE", cur.replace(hour=9, minute=15), nxt.replace(hour=15, minute=30), tries=15)
        cur = nxt + dt.timedelta(days=1)
        time.sleep(1.5)
    days = to_bars(rows)
    return {d: b for d, b in days.items() if len(b) >= 100}      # full sessions only (skips muhurat etc.)

def today_bars(obj):
    t = now()
    rows = get_candles(obj, "NSE", NIFTY_TOKEN, "THREE_MINUTE", t.replace(hour=9, minute=15), t)
    b = to_bars(rows).get(t.date().isoformat(), [])
    cut = mins(t - dt.timedelta(seconds=3))
    return [x for x in b if x["m"] + 3 <= cut]                      # completed 3-min candles only

def today_bars_1m(obj, token=NIFTY_TOKEN, tries=5, wait=None):
    t = now()
    rows = get_candles(obj, "NSE", token, "ONE_MINUTE", t.replace(hour=9, minute=15), t, tries=tries, wait=wait)
    days = {}
    for ts, o, h, l, c, *_ in rows:
        ts = dt.datetime.fromisoformat(ts).astimezone(IST)
        m = mins(ts)
        if 555 <= m <= 929 and ts.date() == t.date():
            days[m] = dict(o=float(o), h=float(h), l=float(l), c=float(c), m=m, step=1)
    cut = mins(t - dt.timedelta(seconds=3))
    return [days[m] for m in sorted(days) if m + 1 <= cut]          # completed 1-min candles only

# ---------------- options ----------------
SCRIP_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
_SCRIP = {}

def load_scrips(name="NIFTY"):
    if not _SCRIP:
        try:
            data = requests.get(SCRIP_URL, timeout=90).json()
            for nm in ("NIFTY", "BANKNIFTY"):
                _SCRIP[nm] = [r for r in data if r.get("exch_seg") == "NFO" and r.get("name") == nm and r.get("instrumenttype") == "OPTIDX"]
            log(f"scrip master: {len(_SCRIP['NIFTY'])} NIFTY, {len(_SCRIP['BANKNIFTY'])} BANKNIFTY options")
        except Exception as e:
            log("scrip master failed " + repr(e))
    return _SCRIP.get(name, [])

def find_option(strike, typ, ref=None, name="NIFTY"):
    """nearest expiry (today's expiry allowed) - same as the backtest"""
    today = ref or now().date(); best = None
    for r in load_scrips(name):
        try:
            exp = dt.datetime.strptime(r["expiry"], "%d%b%Y").date()
            if exp >= today and abs(float(r["strike"]) / 100 - strike) < 0.01 and r["symbol"].endswith(typ):
                if best is None or exp < best[0]:
                    best = (exp, r)
        except Exception:
            continue
    return best

def opt_ltp(obj, r):
    try:
        return float(obj.ltpData("NFO", r["symbol"], r["token"])["data"]["ltp"])
    except Exception:
        return None

def opt_price_at(obj, r, m):
    """option close of the 1-min candle ending at minute m today (used when the bot restarts mid-trade)"""
    try:
        t = now()
        s = t.replace(hour=(m - 1) // 60, minute=(m - 1) % 60, second=0, microsecond=0)
        rows = get_candles(obj, "NFO", r["token"], "ONE_MINUTE", s, s + dt.timedelta(minutes=1))
        return float(rows[0][4]) if rows else None
    except Exception:
        return None

def opt_price_on(obj, r, day, m):
    """option close of the 1-min candle ending at minute m on a past day"""
    try:
        d = dt.datetime.fromisoformat(day).replace(tzinfo=IST)
        s_ = d.replace(hour=(m - 1) // 60, minute=(m - 1) % 60)
        rows = get_candles(obj, "NFO", r["token"], "ONE_MINUTE", s_, s_ + dt.timedelta(minutes=1))
        return float(rows[0][4]) if rows else None
    except Exception:
        return None

def nearest_expiry(ref=None, name="NIFTY"):
    today = ref or now().date(); best = None
    for r in load_scrips(name):
        try:
            exp = dt.datetime.strptime(r["expiry"], "%d%b%Y").date()
            if exp >= today and (best is None or exp < best):
                best = exp
        except Exception:
            continue
    return best

def strike_for(e, side, ref=None):
    """returns (strike, CE/PE, itm depth, days to expiry)"""
    today = ref or now().date()
    exp = nearest_expiry(today)
    dte = (exp - today).days if exp else 3
    depth = itm_depth(dte)
    atm = round(e / 50) * 50
    return ((atm - depth, "CE") if side == 1 else (atm + depth, "PE")) + (depth, dte)

# ---------------- messages ----------------
WHY = {"TARGET": "Target hit 🎯", "SL": "SL hit ❌", "BE": "SL at entry (no loss)", "LOCK": "Locked profit 🔒",
       "TIME": "1 hour no move", "EOD": "Day end 3:15"}

def lots_of(t):
    return t.get("lots", 1) or 1

def entry_msg(t, o, late):
    side = t["side"]; R = t["R"]; e = t["e"]
    k, typ, depth, dte = strike_for(e, side, dt.date.fromisoformat(t["D"]))
    d = delta_for(depth, dte)
    name = f"{o['exp']:%d%b} {k} {typ}".upper() if o.get("exp") else f"{k} {typ}"
    px = o.get("px"); n = lots_of(t)
    head = ("⚠️ LATE - " if late else "") + ("🟢 BUY CE" if side == 1 else "🔴 BUY PE") + f" - {n} LOT"
    lines = ["📘 PDH BOT", head, name]
    if px:
        lines += [f"Price: ₹{px:.0f}", f"SL: ₹{max(px - d * R, 0):.0f}  |  Target: ₹{px + d * abs(t['t2'] - e):.0f}"]
    lines.append(f"(NIFTY {e:.0f} | SL {t['sl']:.0f} | Target {t['t2']:.0f})")
    return "\n".join(lines)

def exit_msg(t, o, cur_opt):
    n = lots_of(t)
    l1 = f"📘 PDH BOT\n⏹ EXIT NOW - {WHY.get(t['why'], t['why'])}"
    if cur_opt and o.get("px"):
        pl = (cur_opt - o['px']) * LOT * n
        l2 = f"₹{o['px']:.0f} → ₹{cur_opt:.0f} = {'+' if pl >= 0 else '-'}₹{abs(pl):,.0f} ({n} lot)"
    else:
        l2 = f"NIFTY {t['pts'] / 2:+.0f} points"
    return l1 + "\n" + l2

def be_msg(t, o, cur):
    return f"📘 PDH BOT\n✅ SL-ஐ entry price-க்கு மாத்துங்க" + (f" (₹{o['px']:.0f})" if o.get("px") else "") + (f"\nNow ₹{cur:.0f}" if cur else "")

def lock_msg(t, o, cur):
    k, typ, depth, dte = strike_for(t["e"], t["side"], dt.date.fromisoformat(t["D"]))
    lv = f"₹{o['px'] + delta_for(depth, dte) * t['R']:.0f}" if o.get("px") else f"NIFTY {t['e'] + t['side'] * t['R']:.0f}"
    return f"📘 PDH BOT\n🔒 SL-ஐ {lv}-க்கு மாத்துங்க (profit lock)" + (f"\nNow ₹{cur:.0f}" if cur else "")

# ---------------- first-candle strategy (NIFTY + BANKNIFTY), messages look different on purpose ----------------
FC_IDX = [   # BANKNIFTY first: on a day both trigger the same way, BANKNIFTY is taken
    dict(key="banknifty", name="BANKNIFTY", token="99926009", lot=30, step=100, head="🟪🟪 BANKNIFTY FIRST CANDLE 🟪🟪"),
    dict(key="nifty", name="NIFTY", token=NIFTY_TOKEN, lot=65, step=50, head="🟣🟣 NIFTY FIRST CANDLE 🟣🟣"),
]
FC_WHY = {"TARGET": "Target hit 🎯", "SL": "SL hit ❌", "EOD": "Day end 3:15"}
FC_APLUS_F = 0.25    # first 5-min range > 25% of 20-day avg day range, or open outside yesterday's range -> 2 lots

def fc_strike(cfg, e, side, ref=None):
    """NIFTY: same ITM rule as the PDH bot.  BANKNIFTY (monthly only): ITM 300."""
    if cfg["key"] == "nifty":
        return strike_for(e, side, ref)
    atm = round(e / 100) * 100
    return ((atm - 300, "CE") if side == 1 else (atm + 300, "PE")) + (300, 9)

def fc_delta(cfg, depth, dte):
    return delta_for(depth, dte) if cfg["key"] == "nifty" else 0.65

def fc_daily(obj, cfg):
    """previous ~30 daily candles -> (yesterday high, low, 20-day avg range) for the A+ check"""
    t = now()
    rows = get_candles(obj, "NSE", cfg["token"], "ONE_DAY", t - dt.timedelta(days=45), t)
    d = [(dt.datetime.fromisoformat(r[0]).astimezone(IST).date(), float(r[2]), float(r[3])) for r in rows]
    d = [x for x in d if x[0] < t.date()]
    if len(d) < 5:
        return None
    rng = [h - l for _, h, l in d[-20:]]
    return dict(pdh=d[-1][1], pdl=d[-1][2], avg=sum(rng) / len(rng))

def fc_hist_daily(obj, cfg, days=80):
    t = now()
    rows = get_candles(obj, "NSE", cfg["token"], "ONE_DAY", t - dt.timedelta(days=days), t)
    return [(dt.datetime.fromisoformat(r[0]).astimezone(IST).date().isoformat(), float(r[2]), float(r[3])) for r in rows]

def fc_dly_for(hist, day):
    d = [x for x in hist if x[0] < day]
    if len(d) < 5:
        return None
    rng = [h - l for _, h, l in d[-20:]]
    return dict(pdh=d[-1][1], pdl=d[-1][2], avg=sum(rng) / len(rng))

def fc_past_days(obj, cfg, start):
    rows = get_candles(obj, "NSE", cfg["token"], "ONE_MINUTE", start.replace(hour=9, minute=15), now())
    byday = {}
    for ts, o_, h, l, c, *_ in rows:
        ts = dt.datetime.fromisoformat(ts).astimezone(IST); m = mins(ts)
        if 555 <= m <= 929 and ts.date().isoformat() < now().date().isoformat():
            byday.setdefault(ts.date().isoformat(), []).append(dict(o=float(o_), h=float(h), l=float(l), c=float(c), m=m, step=1))
    return {D: sorted(v, key=lambda x: x["m"]) for D, v in byday.items()}

def fc_history(obj, start):
    """first-candle trades for past days on both indices, with lots and the same-day priority rule"""
    out = []; per = {}
    for cfg in FC_IDX:
        hd = fc_hist_daily(obj, cfg); days = fc_past_days(obj, cfg, start)
        per[cfg["key"]] = {D: (FC.fc_day(b), b, fc_dly_for(hd, D)) for D, b in days.items()}
    for D in sorted(set(per["nifty"]) | set(per["banknifty"])):
        rs = {k: per[k].get(D, (None, None, None))[0] for k in per}
        keep = fc_keep(rs)
        for cfg in FC_IDX:
            r, b, dly = per[cfg["key"]].get(D, (None, None, None))
            if not r or r["state"] == "skip":
                continue
            if keep and keep != cfg["key"]:
                continue
            out.append((D, cfg, r, 2 if fc_aplus(b, dly) else 1))
    return out

def fc_aplus(bars, dly):
    if not bars or not dly:
        return False
    f = [b for b in bars if b["m"] < 560]
    if not f:
        return False
    o = f[0]["o"]; r5 = max(b["h"] for b in f) - min(b["l"] for b in f)
    return o > dly["pdh"] or o < dly["pdl"] or r5 > FC_APLUS_F * dly["avg"]

def fc_ready_msg(r, cfg, lots):
    typ = "CE" if r["side"] == 1 else "PE"
    what = "ஹை" if r["side"] == 1 else "லோ"
    return (f"{cfg['head']}\n👀 {typ} READY - {lots} LOT" + (" (A+ நாள்)" if lots == 2 else "") + "\n"
            f"முதல் 5 நிமிஷ கேண்டில் {what} {r['lv']:.0f} உடைஞ்சுது\n"
            f"{cfg['name']} {r['zone']:.0f}-க்கு திரும்ப வந்தா தான் BUY {typ}\n"
            f"{hhmm(r['until'])} வரை wait. இப்போ buy பண்ணாதீங்க")

def fc_entry_msg(r, o, late, cfg, lots, ref=None):
    k, typ, depth, dte = fc_strike(cfg, r["e"], r["side"], ref)
    d = fc_delta(cfg, depth, dte)
    name = f"{cfg['name']} {o['exp']:%d%b} {k} {typ}".upper() if o.get("exp") else f"{cfg['name']} {k} {typ}"
    lines = [cfg["head"], ("⚠️ LATE - " if late else "") + f"✅ BUY {typ} NOW - {lots} LOT", name]
    px = o.get("px")
    if px:
        lines += [f"Price: ₹{px:.0f}", f"SL: ₹{max(px - d * r['R'], 0):.0f}  |  Target: ₹{px + d * abs(r['t2'] - r['e']):.0f}"]
    lines.append(f"({cfg['name']} {r['e']:.0f} | SL {r['sl']:.0f} | Target {r['t2']:.0f})")
    return "\n".join(lines)

def fc_exit_msg(r, o, cur, cfg, lots):
    l2 = f"{cfg['name']} {r['pts']:+.0f} points"
    if cur and o.get("px"):
        pl = (cur - o["px"]) * cfg["lot"] * lots
        l2 = f"₹{o['px']:.0f} → ₹{cur:.0f} = {'+' if pl >= 0 else '-'}₹{abs(pl):,.0f} ({lots} lot)"
    return f"{cfg['head']}\n⏹ EXIT NOW - {FC_WHY.get(r['why'], r['why'])}\n{l2}"

def fc_cancel_msg(r, cfg):
    why = "retest வரல" if r.get("why") == "no retest" else "SL லெவல் முதல்ல அடிச்சுது" if r.get("why") == "SL first" else "ரிஸ்க் சரியில்ல"
    return f"{cfg['head']}\n❎ {why} - இன்னைக்கு ட்ரேட் இல்ல"

def fc_switch_msg(cfg):
    return f"{cfg['head']}\n↪️ BANKNIFTY-லயும் அதே setup வந்துருக்கு - NIFTY வேண்டாம், BANKNIFTY மட்டும் எடுங்க"

def fc_as_trade(r, cfg, lots, day=None):
    """first-candle result in the PDH trade-log format (pts doubled like the engine)"""
    return dict(D=day or now().date().isoformat(), nm="firstCandle" + ("" if cfg["key"] == "nifty" else "BN"), side=r["side"],
                e=r["e"], R=r["R"], em=r["em"], xm=r["xm"], why=r["why"], pts=2 * r["pts"], lots=lots, lotsize=cfg["lot"])

def fc_keep(rs):
    """both indices set up the same way today -> keep one (restart safe: decided only from the candles).
    keep NIFTY only if it entered first; otherwise BANKNIFTY."""
    bn, ni = rs.get("banknifty"), rs.get("nifty")
    act = lambda r: r is not None and r.get("state") in ("wait", "open", "closed")
    if not (act(bn) and act(ni)) or bn["side"] != ni["side"]:
        return None
    ent = lambda r: r["state"] in ("open", "closed")
    if ent(ni) and (not ent(bn) or ni["em"] < bn["em"]):
        return "nifty"
    return "banknifty"

# ---------------- trade log (saved in GitHub: data/pdh_trades.csv) ----------------
TRADE_LOG = os.path.join("data", "pdh_trades.csv")

def save_trade(t, o, cur_opt):
    os.makedirs("data", exist_ok=True)
    new = not os.path.exists(TRADE_LOG)
    k, typ, depth, dte = strike_for(t["e"], t["side"], dt.date.fromisoformat(t["D"]))
    sym = o["r"]["symbol"] if o.get("r") else f"{k}{typ}"
    pts = t["pts"] / 2
    op_in, op_out = o.get("px"), cur_opt
    rs = round((op_out - op_in) * t.get("lotsize", LOT) * lots_of(t)) if (op_in and op_out) else ""
    with open(TRADE_LOG, "a", encoding="utf-8") as f:
        if new:
            f.write("date,setup,type,option,entry_time,nifty_entry,risk_pts,exit_time,exit_reason,nifty_points,option_buy,option_sell,rs_total,lots\n")
        f.write(f"{t['D']},{t['nm']},{typ},{sym},{hhmm(t['em'])},{t['e']:.1f},{t['R']:.1f},{hhmm(t['xm'])},{t['why']},"
                f"{pts:+.1f},{op_in or ''},{op_out or ''},{rs},{lots_of(t)}\n")

def mark_run():
    os.makedirs("data", exist_ok=True)
    with open(os.path.join("data", "pdh_last_run.txt"), "w") as f:
        f.write(f"{now():%Y-%m-%d %H:%M} {MODE}\n")

# ---------------- modes ----------------
def setup_days(obj):
    hist = history(obj, HIST_DAYS)
    if len(hist) < 25:
        raise RuntimeError(f"history too short: {len(hist)} days")
    return hist

def replay(obj, n_days=10):
    days = setup_days(obj)
    DL = sorted(days)
    months = sorted({d[:7] for d in DL[-n_days:]})
    lines = [f"REPLAY - kadaisi {n_days} trading naal (PDH/PDL bot)"]
    tot = 0.0
    for mth in months:
        tr, c, st = E.run_month(days, DL, mth)
        for t in tr:
            if t["D"] < DL[-n_days]:
                continue
            p = t["pts"] / 2
            tot += p - E.COST_PTS
            typ = "CE" if t["side"] == 1 else "PE"
            lines.append(f"{t['D'][5:]} {hhmm(t['em'])} {typ} {t['nm']} x{t.get('lots', 1)} @ {t['e']:.0f}  R {t['R']:.0f}  ->  {t['why']} {hhmm(t['xm'])}  {p:+.0f}")
        if st:
            lines.append(f"{mth}: monthly stop (-250) hit")
    lines.append(f"Total (1 lot, charges kazhichu): {tot:+.0f} NIFTY points")
    tg("\n".join(lines))
    # first-candle strategy (NIFTY + BANKNIFTY) on 1-min data
    try:
        hist = fc_history(obj, now() - dt.timedelta(days=20))
        days = sorted({D for D, *_ in hist})[-n_days:]
        fl = [f"🟣🟪 FIRST CANDLE REPLAY - kadaisi {n_days} naal (A+ = 2 lot, illana 1)"]; ft = 0.0
        for D, cfg, r, lots in hist:
            if D not in days:
                continue
            typ = "CE" if r["side"] == 1 else "PE"
            if r["state"] == "closed":
                rs = (r["pts"] - E.COST_PTS * r["K"]) * 0.65 * cfg["lot"] * lots; ft += rs
                fl.append(f"{D[5:]} {cfg['name']} {hhmm(r['em'])} {typ} x{lots} @ {r['e']:.0f} R {r['R']:.0f} -> {r['why']} {hhmm(r['xm'])} {r['pts']:+.0f} (≈₹{rs:+,.0f})")
            else:
                fl.append(f"{D[5:]} {cfg['name']} {typ} {r['state']} ({r.get('why', '')})")
        fl.append(f"Total (approx, charges kazhichu): ₹{ft:+,.0f}")
        tg("\n".join(fl))
    except Exception as e:
        log("fc replay error " + repr(e)[:200])

def backtest(obj):
    """monthly result for the last ~6 months on Angel data (compare with the Dhan backtest)"""
    days = history(obj, 600)
    DL = sorted(days)
    lines = ["BACKTEST (Angel 3m data) - month | trades | NIFTY points (2 lots on A+ days, after charges)"]
    for mth in sorted({d[:7] for d in DL})[1:]:
        if DL.index(next(d for d in DL if d.startswith(mth))) < 21:
            continue
        tr, c, st = E.run_month(days, DL, mth)
        real = sum((t["pts"] / 2 - E.COST_PTS) * t.get("lots", 1) for t in tr)
        for t in tr:
            log(f"BT {t['D']} {hhmm(t['em'])} {t['nm']} {t['side']} e {t['e']:.1f} R {t['R']:.1f} {t['why']} {hhmm(t['xm'])} {t['pts'] / 2:+.1f} lots {t.get('lots', 1)}")
        lines.append(f"{mth}: {len(tr)} | {real:+.0f}" + ("  (month stop)" if st else ""))
    tg("\n".join(lines))

def demo(obj, month=None):
    """TEST: send this month's trades (PDH bot + first candle) as the same live messages, in time order"""
    days = setup_days(obj)
    DL = sorted(days)
    month = month or DL[-1][:7]
    trades, _, _ = E.run_month(days, DL, month)
    ev = []                                   # (day, minute, order, message)
    for t in trades:
        k, typ, _, _ = strike_for(t["e"], t["side"], dt.date.fromisoformat(t["D"]))
        bo = find_option(k, typ, dt.date.fromisoformat(t["D"]))
        o = {}
        if bo:
            o = dict(r=bo[1], exp=bo[0], px=opt_price_on(obj, bo[1], t["D"], t["em"]))
        px = lambda m: opt_price_on(obj, o["r"], t["D"], m) if o.get("r") else None
        ev.append((t["D"], t["em"], 1, entry_msg(t, o, False)))
        if t["be_m"] and t["xm"] > t["be_m"]:
            ev.append((t["D"], t["be_m"], 2, be_msg(t, o, px(t["be_m"]))))
        if t["lock_m"] and t["xm"] > t["lock_m"]:
            ev.append((t["D"], t["lock_m"], 3, lock_msg(t, o, px(t["lock_m"]))))
        ev.append((t["D"], t["xm"], 4, exit_msg(t, o, px(t["xm"]))))
    nfc = 0
    try:
        start = dt.datetime.fromisoformat(month + "-01").replace(tzinfo=IST)
        for D, cfg, r, lots in fc_history(obj, start):
            ev.append((D, r["ready_m"], 0, fc_ready_msg(r, cfg, lots)))
            if r["state"] == "cancel":
                ev.append((D, r.get("xm", r["until"]), 4, fc_cancel_msg(r, cfg))); continue
            if r["state"] != "closed":
                continue
            nfc += 1
            ref = dt.date.fromisoformat(D)
            kk, typ, _, _ = fc_strike(cfg, r["e"], r["side"], ref)
            bo = find_option(kk, typ, ref, name=cfg["name"])
            o = {}
            if bo:
                o = dict(r=bo[1], exp=bo[0], px=opt_price_on(obj, bo[1], D, r["em"] + 1))
            ev.append((D, r["em"] + 1, 1, fc_entry_msg(r, o, False, cfg, lots, ref)))
            cur = opt_price_on(obj, o["r"], D, r["xm"]) if o.get("r") else None
            ev.append((D, r["xm"], 4, fc_exit_msg(r, o, cur, cfg, lots)))
    except Exception as e:
        log("fc demo error " + repr(e)[:200])
    tg(f"🧪 TEST - {month} trades, live messages maadhiri (real trade illa)")
    for D, m, _, msg in sorted(ev, key=lambda x: (x[0], x[1], x[2])):
        day = dt.date.fromisoformat(D).strftime("%d %b")
        tg(f"📅 {day} {hhmm(m)}\n" + msg); time.sleep(2)
    tg(f"🧪 TEST mudinjathu - PDH bot {len(trades)} trades, first candle {nfc} trades")

def check_today(obj):
    """diagnostic: today's trades so far by the bot logic (Angel data), printed to the log only"""
    hist = setup_days(obj)
    today = now().date().isoformat()
    hist.pop(today, None)
    bars = today_bars(obj)
    days = dict(hist); days[today] = bars
    DL = sorted(days)
    i = DL.index(today)
    k = E.month_k(days, DL, today[:7])
    p = days[DL[i - 1]]
    log(f"CHECK {today}: bars {len(bars)} last {hhmm(bars[-1]['m'] + 3) if bars else '-'} | PDH {max(r['h'] for r in p):.1f} PDL {min(r['l'] for r in p):.1f} | k {k:.3f}")
    for b in E.agg(bars, 15):
        log(f"CHECK 15m {hhmm(b['s'])} o {b['o']:.1f} h {b['h']:.1f} l {b['l']:.1f} c {b['c']:.1f}")
    trades, mpts, stopped = E.run_month(days, DL, today[:7], live=True)
    log(f"CHECK month pts {mpts:+.0f} stopped {stopped}")
    try:
        for cfg in FC_IDX:
            log(f"CHECK FIRST CANDLE {cfg['name']} {FC.fc_day(today_bars_1m(obj, cfg['token']))}")
    except Exception as e:
        log("CHECK FC error " + repr(e)[:200])
    for t in trades:
        if t["D"] == today:
            log(f"CHECK TRADE {t['nm']} side {t['side']} em {hhmm(t['em'])} e {t['e']:.1f} R {t['R']:.1f} why {t['why']} xm {hhmm(t['xm'])}")

def live(obj):
    mark_run()
    hist = setup_days(obj)
    today = now().date().isoformat()
    hist.pop(today, None)
    month = today[:7]
    load_scrips()
    DLh = sorted(hist)
    regime = E.regime_on(hist, DLh, month)
    log(f"adaptive rule: all setups {'ON' if regime else 'OFF (only rejFC + srRej)'} this month")
    if mins(now()) >= END_MIN:
        log("started after end time - nothing to do"); return
    if mins(now()) < 500:
        log("started before 8:20 (late GitHub schedule) - exit, the 9:05 run will handle today"); return
    if RESP_START == 0:
        tg(f"✅ Bot ON ({now():%d %b})")
    sent = set(); opts = {}; stop_sent = False; last_bar = None; empty_since = None
    FCS = {c["key"]: dict(cfg=c, done=False, o={}, sent=set(), r=None, lots=None, dly=None) for c in FC_IDX}
    fcg = dict(last=0.0)
    pdh_open = dict(now=False)            # is a PDH-bot trade open right now (for the 1-lot rule)

    def fc_all_done():
        return all(x["done"] for x in FCS.values())

    def fc_open_other(key):
        return pdh_open["now"] or any(k != key and x["r"] is not None and x["r"].get("state") == "open" and not x["done"]
                                      for k, x in FCS.items())

    def fc_step():
        """first-candle strategy on NIFTY + BANKNIFTY: recomputed from today's 1-min candles (restart safe)"""
        m = mins(now())
        if fc_all_done() or m < 561 or time.time() - fcg["last"] < 50:
            return
        fcg["last"] = time.time()
        bars = {}
        for k, x in FCS.items():
            if x["done"]:
                continue
            bars[k] = today_bars_1m(obj, x["cfg"]["token"])
            x["r"] = FC.fc_day(bars[k])
            if x["dly"] is None:
                try:
                    x["dly"] = fc_daily(obj, x["cfg"]) or {}
                except Exception as e:
                    log("fc daily error " + repr(e)[:150]); x["dly"] = {}
        keep = fc_keep({k: x["r"] for k, x in FCS.items()})
        if keep:
            drop = "nifty" if keep == "banknifty" else "banknifty"
            d = FCS[drop]
            if not d["done"]:
                d["done"] = True
                if drop == "nifty" and "ready_tg" in d["sent"] and "entry" not in d["sent"]:
                    tg(fc_switch_msg(d["cfg"]))
                log(f"first candle: both indices same side - keep {keep}, drop {drop}")
        for k, x in FCS.items():
            if x["done"]:
                continue
            cfg, r = x["cfg"], x["r"]
            if r is None:
                if m >= 572:
                    x["done"] = True; log(f"first candle {k}: no break by 9:30")
                continue
            st = r["state"]
            if st == "skip":
                x["done"] = True; log(f"first candle {k}: break against first candle colour - skip"); continue
            if x["lots"] is None:
                x["lots"] = 2 if fc_aplus(bars.get(k), x["dly"]) else 1
            if st == "wait" and "ready" not in x["sent"]:
                x["sent"].add("ready")
                if r["ready_m"] >= RESP_START:
                    tg(fc_ready_msg(r, cfg, x["lots"])); x["sent"].add("ready_tg")
            if st == "cancel":
                x["done"] = True
                if "ready_tg" in x["sent"]:
                    tg(fc_cancel_msg(r, cfg))
                log(f"first candle {k}: cancelled ({r.get('why')})"); continue
            if st in ("open", "closed"):
                o = x["o"]
                if not o:
                    if fc_open_other(k):
                        x["lots"] = 1                     # another trade already open -> 1 lot only
                    kk, typ, _, _ = fc_strike(cfg, r["e"], r["side"])
                    bo = find_option(kk, typ, name=cfg["name"])
                    if bo:
                        o.update(r=bo[1], exp=bo[0])
                        o["px"] = opt_ltp(obj, bo[1]) if r["em"] >= m - 4 else (opt_price_at(obj, bo[1], r["em"] + 1) or opt_ltp(obj, bo[1]))
                if "entry" not in x["sent"]:
                    x["sent"].add("entry")
                    if r["em"] >= RESP_START:
                        tg(fc_entry_msg(r, o, r["em"] < m - 4, cfg, x["lots"]))
                if st == "closed" and "exit" not in x["sent"]:
                    x["sent"].add("exit"); x["done"] = True
                    if r["xm"] >= RESP_START:
                        cur = opt_ltp(obj, o["r"]) if o.get("r") else None
                        tg(fc_exit_msg(r, o, cur, cfg, x["lots"]))
                        try:
                            save_trade(fc_as_trade(r, cfg, x["lots"]), o, cur)
                        except Exception as e:
                            log("save_trade error " + repr(e)[:200])
            log(f"first candle {k}: {st} side {r['side']} lv {r['lv']:.1f} lots {x['lots']}" + (f" e {r['e']:.1f} sl {r['sl']:.1f} t2 {r['t2']:.1f}" if "e" in r else ""))

    while True:
        try:
            t_now = now()
            if mins(t_now) >= END_MIN:
                break
            if mins(t_now) < 558:
                time.sleep(30); continue
            try:
                fc_step()
            except Exception as e:
                log("first candle ERROR " + repr(e)[:300])
            # fetch 3-min candles only when a new one has closed (saves Angel API calls)
            if last_bar is not None:
                secs = t_now.hour * 3600 + t_now.minute * 60 + t_now.second
                due = (last_bar + 6) * 60 + 8
                if secs < due:
                    time.sleep(max(5, min(due - secs, 60 if not fc_all_done() else 190)))
                    continue
            bars = today_bars(obj)
            if not bars:
                if mins(t_now) >= 600:
                    log("no candles today - holiday?")
                    if RESP_START == 0:
                        tg("Market leave - bot OFF")
                    return
                time.sleep(30); continue
            if bars[-1]["m"] == last_bar:
                time.sleep(20); continue
            last_bar = bars[-1]["m"]
            days = dict(hist); days[today] = bars
            DL = sorted(days)
            trades, mpts, stopped = E.run_month(days, DL, month, live=True, regime=regime)
            prior_stop = False
            if stopped and not any(t["D"] == today for t in trades):
                prior_stop = True
            if prior_stop and not stop_sent:
                stop_sent = True
                if RESP_START == 0:
                    tg("⛔ Monthly loss limit hit - indha maasam trade illa")
            pdh_open["now"] = any(x["open"] for x in trades if x["D"] == today)
            for t in [x for x in trades if x["D"] == today]:
                key = t["em"]
                o = opts.setdefault(key, {})
                if "lots" not in o:
                    fc_busy = any(x["r"] is not None and x["r"].get("state") == "open" for x in FCS.values())
                    o["lots"] = 1 if fc_busy else lots_of(t)
                t = dict(t, lots=o["lots"])
                if not o.get("r"):
                    k, typ, _, _ = strike_for(t["e"], t["side"])
                    bo = find_option(k, typ)
                    if bo:
                        o.update(r=bo[1], exp=bo[0])
                        if t["em"] >= mins(t_now) - 4:
                            o["px"] = opt_ltp(obj, bo[1])
                        else:
                            o["px"] = opt_price_at(obj, bo[1], t["em"]) or opt_ltp(obj, bo[1])
                if ("e", key) not in sent:
                    sent.add(("e", key))
                    if t["em"] >= RESP_START:
                        tg(entry_msg(t, o, late=t["em"] < mins(t_now) - 5))
                if t["be_m"] and ("b", key) not in sent:
                    sent.add(("b", key))
                    if t["be_m"] >= RESP_START and (t["open"] or t["xm"] > t["be_m"]):
                        cur = opt_ltp(obj, o["r"]) if o.get("r") else None
                        tg(be_msg(t, o, cur))
                if t["lock_m"] and ("l", key) not in sent:
                    sent.add(("l", key))
                    if t["lock_m"] >= RESP_START and (t["open"] or t["xm"] > t["lock_m"]):
                        cur = opt_ltp(obj, o["r"]) if o.get("r") else None
                        tg(lock_msg(t, o, cur))
                if not t["open"] and ("x", key) not in sent:
                    sent.add(("x", key))
                    if t["xm"] >= RESP_START:
                        cur = opt_ltp(obj, o["r"]) if o.get("r") else None
                        tg(exit_msg(t, o, cur))
                        try:
                            save_trade(t, o, cur)
                        except Exception as e:
                            log("save_trade error " + repr(e)[:200])
            log(f"bar {hhmm(last_bar + 3)} | today trades {sum(1 for x in trades if x['D'] == today)} | month {mpts:+.0f}")
        except Exception as e:
            msg = repr(e).lower()
            log("ERROR " + repr(e)[:300])
            if "access rate" in msg:
                time.sleep(30)
            elif any(w in msg for w in ("token", "session", "invalid", "unauthor")):
                try:
                    obj = angel_login()
                except Exception as e2:
                    log("relogin failed " + repr(e2)[:200])
        # wake up just after the next 3-min candle closes
        t = now()
        wait = (3 - (t.minute % 3)) * 60 - t.second + 8
        if not fc_all_done() and mins(t) >= 558:
            wait = min(wait, 60)                      # first-candle trade needs 1-min checks
        time.sleep(max(5, min(wait, 190)))
    if END_MIN >= 920:
        tg("Bot OFF")

def main():
    obj = angel_login()
    log(f"Angel login OK, mode {MODE}")
    if MODE == "yes":
        p = obj.ltpData("NSE", NIFTY_SYM, NIFTY_TOKEN)["data"]["ltp"]
        k, typ, depth, dte = strike_for(float(p), 1)
        bo = find_option(k, typ)
        ot = f"{bo[1]['symbol']} = ₹{opt_ltp(obj, bo[1])}" if bo else "option kidaikkala"
        tg(f"✅ Bot connected!\nNIFTY {p}\nToday ITM {depth} ({dte} days to expiry): {ot}")
    elif MODE == "check":
        check_today(obj)
    elif MODE == "demo":
        demo(obj)
    elif MODE == "replay":
        replay(obj)
    elif MODE == "backtest":
        backtest(obj)
    else:
        live(obj)

if __name__ == "__main__":
    main()
