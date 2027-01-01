# எந்த signal-ஐ எடுக்கணும், எதை விடணும்: ஒரே நேரத்துல ஒரு trade, நஷ்டத்துக்கு அப்புறம் நிறுத்தம், SL limit.
import csv, os
import settings as C
import strategies as X

TRADES = os.path.join("data", "trades.csv")

# கூடுதல் exit விதிகள் (ATR-ல):  sl = SL இதுக்கு மேல போகாது.  be = இவ்வளவு லாபம் வந்து திரும்ப entry-க்கு வந்தா வெளிய.
# ts = (நிமிஷம், x): இத்தனை நிமிஷத்துல x லாபம் கூட வரலன்னா வெளிய
EXTRA = {"pdh": dict(sl=0.2, be=0.4, ts=(90, 0.1)), "mid": dict(be=0.4), "fc": dict(ts=(90, 0.1))}
PDH_WHY = {"TIME": "1h"}

def money(pts, minutes):
    """₹ of a finished trade, worked out from the NIFTY points (used for day stop and month stop)"""
    return (pts * 0.77 - 0.04 * minutes) * C.LOT - C.COST

def month_so_far(day):
    """₹ of this month before `day`, from data/trades.csv"""
    tot = 0.0
    if os.path.exists(TRADES):
        for r in csv.DictReader(open(TRADES, encoding="utf-8")):
            if r["date"] < day and r["date"][:7] == day[:7]:
                tot += float(r["rs_total"]) if r["rs_total"] else money(float(r["nifty_points"]), 60)
    return tot

def sl_limit(key, atr):
    if key in X.NEW:
        return 1e9                                        # their SL is already limited in strategies.py
    return min(C.MAX_SL_POINTS, EXTRA.get(key, {}).get("sl", 1e9) * atr)

def early_exit(b, it, atr):
    """None, or (minute, price, why) when an EXTRA rule or the SL limit ends the trade before its own exit"""
    r = EXTRA.get(it["key"], {}); s, e = it["side"], it["entry"]; best = 0.0; lim = sl_limit(it["key"], atr); end = it.get("t_out")
    for m, o, h, l, c in b:
        if m < it["t_in"]:
            continue
        if end is not None and m >= end:
            break
        against, fav = (e - l, h - e) if s > 0 else (h - e, e - l)
        if against >= lim:
            return m, e - s * lim, "SL"
        if r.get("be") and best >= r["be"] * atr and against >= 0.02 * atr:
            return m, e - s * 0.02 * atr, "BE"
        best = max(best, fav)
        if r.get("ts") and m - it["t_in"] >= r["ts"][0] and best < r["ts"][1] * atr:
            return m, c, "NOGO"
    return None

# ================= ஒரு தடவை SKIP / BUY சொன்னா அந்த நாள் முழுக்க அதே தான் =================
# Angel கடைசி candle-ஐ அடுத்த நிமிஷம் திருத்தும், அப்போ அதே signal வேற மாதிரி தெரியலாம் (24 Dec: SKIP 9:45, BUY 9:46, SKIP 9:48).
def decide(dec, it, upto):
    """dec = {signal id: {take, skip, hold, it = the trade as last seen, seen}}; the first decision wins"""
    d = dec.setdefault(it["id"], dict(take=not it["skip"], skip=it["skip"], hold=it.get("hold")))
    if d["take"]:
        d.update(it=dict(it["parts"][0] if it.get("parts") else it), seen=upto)

def keep_following(d, b):
    """a trade that was entered but is no longer found in the corrected candles: follow it with its last known SL and target"""
    it = dict(d["it"]); s, e = it["side"], it["entry"]
    if it["state"] == "closed":
        return it
    t = it.get("t_raw") or {}; sl = it["sl"] if it.get("csl") is None else it["csl"]
    sl = e + s * t["R"] if t.get("lock_m") else e if t.get("be_m") else sl
    for m, o, h, l, c in b:
        if m < max(d["seen"], it["t_in"]):
            continue
        px, why = None, ""
        if (l <= sl) if s > 0 else (h >= sl):
            px, why = sl, "SL" if (e - sl) * s > 0 else "BE" if sl == e else "TRAIL"
        elif it.get("tg") and ((h >= it["tg"]) if s > 0 else (l <= it["tg"])):
            px, why = it["tg"], "TARGET"
        elif m >= X.sell_minute(it["key"], it["t_in"]):
            px, why = c, "EOD"
        if px is not None:
            it.update(state="closed", t_out=m, exit=px, why=why, pts=(px - e) * s)
            if t:
                it["t_raw"] = dict(t, open=False, xm=m)
            return it
    it["state"] = "open"
    return it

# ================= Hold on 2nd Signal =================
# ஒரு trade open-ல இருக்கும்போது அதே பக்கம் இன்னொரு signal வந்தா: புதுசா வாங்காது, இருக்கிறதை விற்காம வெச்சிருக்கும்.
# ரெண்டுல கடைசியா எது "வெளிய வா"ன்னு சொல்லுதோ அப்போ தான் விற்கும்.
def open_at(taken, t):
    return [x for x in taken if x["t_in"] <= t and (x.get("t_out") is None or t < x["t_out"])]

def hold_with(it, taken):
    """the open trade that this signal keeps open, or None"""
    if it["t_in"] >= C.LAST_ENTRY:
        return None
    for x in open_at(taken, it["t_in"]):
        if x["side"] == it["side"] and (x["entry"] - it["entry"]) * it["side"] + abs(it["entry"] - it["sl"]) <= C.HOLD_RISK:
            return x
    return None

def stop_now(it):
    """this signal's own SL at the moment (NIFTY level)"""
    s, e, t = it["side"], it["entry"], it.get("t_raw") or {}
    sl = e + s * t["R"] if t.get("lock_m") else e if t.get("be_m") else it["sl"] if it.get("csl") is None else it["csl"]
    return s * max(s * sl, s * it["sl"])

def hold(x, it):
    """join signal `it` to the open trade x: x is over only when every part is over"""
    x.setdefault("parts", [dict(x)]).append(it); it["hold"] = x["id"]; P, s = x["parts"], x["side"]
    live = [p for p in P if p["state"] != "closed"]
    for k in ("t_out", "pts", "why", "exit"):
        x.pop(k, None)
    if live:
        tg = [p["tg"] for p in live if p.get("tg")]
        x.update(state="open", stop=s * min(s * stop_now(p) for p in live), goal=s * max(s * g for g in tg) if len(tg) == len(live) else None,
                 until=max(live, key=lambda p: X.sell_minute(p["key"], p["t_in"])))
    else:
        z = max(P, key=lambda p: p["t_out"])
        x.update(state="closed", t_out=z["t_out"], why=z.get("why", ""), pts=z["pts"] + s * (z["entry"] - x["entry"]))

# ================= இன்னைக்கு வந்த எல்லா signal, எடுத்தது / விட்டது =================
def book(pdh_trades, b, upto, ctx, dec=None):
    """[trade] in time order. it["skip"] = None means it is taken, otherwise the reason. it["hold"] = id of the open trade it was joined to (nothing new is bought).
    dec: decisions already made today"""
    atr = ctx["atr"]; items = []; running = dec is not None; dec = dec or {}
    for t in pdh_trades:
        it = dict(id=f"pdh{t['em']}", key="pdh", side=t["side"], t_in=t["em"], t_raw=t, entry=t["e"], sl=t["sl"], R=t["R"], tg=t["t2"],
                  skip=X.pdh_skip(b, t, atr), state="open" if t["open"] else "closed")
        if not t["open"]:
            it.update(t_out=t["xm"], why=PDH_WHY.get(t["why"], t["why"]), pts=t["pts"] / 2)
        items.append(it)
    for s in X.all_signals(b, upto, ctx, [t["em"] for t in pdh_trades]):
        r = X.simulate(b, s, b[-1][4])
        if not r or r["state"] == "invalid":
            continue
        it = dict(id=s["key"], key=s["key"], side=s["side"], t_in=s["t"], skip=s["skip"], **r)
        if r["state"] == "closed":
            it["pts"] = (r["exit"] - r["entry"]) * s["side"]
        items.append(it)
    ids = {x["id"] for x in items}
    items += [keep_following(d, b) for i, d in dec.items() if d["take"] and i not in ids and d.get("it")]
    for it in items:
        if it["id"] in dec:
            it["skip"] = None if dec[it["id"]]["take"] else dec[it["id"]]["skip"]
        if it["skip"]:
            continue
        lim = sl_limit(it["key"], atr)
        if abs(it["entry"] - it["sl"]) > lim:
            it["sl"] = it["entry"] - it["side"] * lim; it["R"] = lim
        x = early_exit(b, it, atr)
        if x:
            it.update(state="closed", t_out=x[0], exit=x[1], why=x[2], pts=(x[1] - it["entry"]) * it["side"])
    items.sort(key=lambda x: x["t_in"]); taken = []; before = month_so_far(ctx["day"])
    entered = [x for x in items if x["id"] in dec and not x["skip"] and not dec[x["id"]].get("hold")]
    for it in items:
        if it["skip"]:
            continue
        if it["id"] in dec:                               # an entered trade is never judged again
            x = next((x for x in taken if x["id"] == dec[it["id"]].get("hold")), None)
        else:
            x = None if running and upto - it["t_in"] > C.LATE_MINUTES else hold_with(it, taken)
            if not x:
                it["skip"] = reason(it, taken, entered, before)
        if x:
            hold(x, it); continue
        if not it["skip"]:
            taken.append(it)
    return items

def reason(it, taken, entered, before):
    """why this signal must be left out, or None"""
    t = it["t_in"]
    if t >= C.LAST_ENTRY:
        return "14:00-க்கு மேல புது entry இல்ல"
    if len(taken) >= C.MAX_TRADES:
        return f"இன்று {C.MAX_TRADES} trade முடிஞ்சது"
    if len(open_at(taken, t)) >= C.MAX_OPEN or any(x["t_in"] > t for x in entered):
        return "ஏற்கனவே ஒரு trade open"
    done = [money(x.get("pts", 0), x["t_out"] - x["t_in"]) for x in taken if x.get("t_out") is not None and x["t_out"] <= t]
    losses = sum(v < 0 for v in done)
    if losses and not (losses == 1 and it["key"] in C.SECOND_CHANCE):
        return "Day Stop - இன்று நஷ்டம் வந்துடுச்சு"
    if before + sum(done) <= -C.MONTH_STOP:
        return f"Monthly stop (−₹{C.MONTH_STOP:,})"
    return None
