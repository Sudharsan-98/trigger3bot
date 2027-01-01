# 13 strategies: எப்போ entry, எந்த பக்கம், SL எங்க, எப்போ exit.  (PDH bot மட்டும் pdh.py-ல இருக்கு)
#
# b      = இன்னைக்கு 1 நிமிஷ candles [(minute, open, high, low, close)]   9:15 = minute 555
# upto   = இந்த நிமிஷம் வரைக்கும் தெரியும், அதுக்கு மேல எதுவும் பார்க்காது
# ctx    = நேத்து வரை உள்ள விஷயங்கள் (day_facts)
# atr    = கடைசி 14 நாள் சராசரி ஆட்டம் (points)
# side   = 1 CE, -1 PE
# signal = dict(key, t = entry minute, side, slf = SL from the entry price, exit = எப்படி வெளிய வரணும், skip = காரணம் / None)
import collections
import settings as C

NEW = ("quiet", "uturn", "gapc", "gapp", "morn")          # these four share one exit rule: sim_new
QUIET = 0.15                                              # last hour moved less than 0.15 ATR: no entry

# ================= candles, averages =================
def agg(b, step, upto=None):
    """1-min candles -> step-min candles [start, o, h, l, c]; a candle still forming at `upto` is left out"""
    g = collections.OrderedDict()
    for m, o, h, l, c in b:
        k = 555 + (m - 555) // step * step
        if k in g:
            x = g[k]; x[2] = max(x[2], h); x[3] = min(x[3], l); x[4] = c
        else:
            g[k] = [k, o, h, l, c]
    return [x for x in g.values() if upto is None or x[0] + step <= upto]

def five(b):
    """{0: (o, h, l, c), ...} 5-min candles by position (0 = 9:15)"""
    return {(x[0] - 555) // 5: x[1:] for x in agg(b, 5)}

def range30(f, q):
    """how far NIFTY moved in the 30 minutes up to 5-min candle q"""
    z = [f[i] for i in range(q - 5, q + 1) if i in f]
    return max(x[1] for x in z) - min(x[2] for x in z) if z else None

def ema(e, closes):
    """EMA 21 and 55 after each close, starting from e"""
    e21, e55 = e or (None, None); out = []
    for c in closes:
        e21 = c if e21 is None else e21 + (c - e21) * 2 / 22
        e55 = c if e55 is None else e55 + (c - e55) * 2 / 56
        out.append((e21, e55))
    return out

# ================= நேத்து வரை உள்ள விஷயங்கள் =================
def trend20(closes):
    """'up' / 'down' / 'range' from the last 20 days"""
    if len(closes) < 22:
        return "range"
    e = None
    for c in closes[:-1]:
        e = c if e is None else e + (c - e) * 2 / 21
    pc = closes[-1]; r = pc / closes[-21] - 1
    return "up" if r > 0.02 and pc > e else "down" if r < -0.02 and pc < e else "range"

def day_facts(day, h1, daily, is_expiry):
    """h1: {date: 1-min candles} of earlier days, daily: [(date, o, h, l, c)] of earlier days"""
    dl = sorted(d for d in h1 if d < day); hlc = [(max(x[2] for x in h1[d]), min(x[3] for x in h1[d]), h1[d][-1][4]) for d in dl]
    if len(dl) < 21:
        raise RuntimeError(f"history too short: {len(dl)} days")
    e = None
    for d in dl:
        e = ema(e, [z[4] for z in agg(h1[d], 15)])[-1]
    atr = sum(max(hlc[j][0] - hlc[j][1], abs(hlc[j][0] - hlc[j - 1][2]), abs(hlc[j][1] - hlc[j - 1][2])) for j in range(len(dl) - 14, len(dl))) / 14
    ctx = dict(day=day, prev=hlc[-1], atr=atr, ema=e, expiry=is_expiry, trend=trend20([r[4] for r in daily][-60:]))
    # for Counter Trend
    ctx["last"] = dict(po=daily[-1][1], pc=daily[-1][4], adr=sum(r[2] - r[3] for r in daily[-14:]) / 14, m20=sum(r[4] for r in daily[-20:]) / 20) if len(daily) >= 20 else {}
    # for Morning Turn, Quiet Day Push, U-Turn, Big Gap Wake-up
    dl = dl[-20:]; y = h1[dl[-1]]; f = list(five(y).values()); r30 = [five(h1[d]) for d in dl]
    norm = {q: sum(v) / len(v) for q in range(5, 57) for v in [[x for x in (range30(g, q) for g in r30) if x is not None]] if v}
    ctx["old"] = dict(c1=y[-1][4], hi=max(x[2] for x in y), lo=min(x[3] for x in y), c5=h1[dl[-5]][-1][4],
                      avg=sum((x[1] + x[2] + x[3]) / 3 for x in f) / len(f), oc10=sum(h1[d][-1][4] - h1[d][0][1] for d in dl[-10:]), norm=norm)
    return ctx

# ================= STRATEGIES =================
def first_15m(b, upto, ctx):
    """First 15m PE: முதல் 15 நிமிஷ low உடைஞ்சு, திரும்ப தொட்டு, கீழ close ஆனா PE.  SL = முதல் 15 நிமிஷ high"""
    if not b:
        return None
    o, pc, atr = b[0][1], ctx["prev"][2], ctx["atr"]
    if (o - pc) / (o / 25000) < -30:                      # gap down over 30 points
        return None
    f = agg(b, 5, upto)
    if len(f) < 3:
        return None
    hi = max(z[2] for z in f[:3]); lo = min(z[3] for z in f[:3]); sd = 0
    if hi - lo > 0.3 * atr:
        return None
    for z in f[3:]:
        if z[0] > 660:
            return None
        if sd == 0:
            sd = 1 if z[4] > hi else -1 if z[4] < lo else 0; continue
        if (sd == 1 and z[4] < lo) or (sd == -1 and z[4] > hi):
            return None
        lv = hi if sd == 1 else lo
        if (z[3] <= lv if sd == 1 else z[2] >= lv) and (z[4] > lv if sd == 1 else z[4] < lv):
            if sd == 1:
                return None
            before = [x for x in b if x[0] < z[0] + 5]
            small = max(x[2] for x in before) - min(x[3] for x in before) < 0.3 * atr
            return dict(key="fc", t=z[0] + 5, side=-1, slf=lambda e: hi, exit=dict(k="eod"), skip="day range < 0.3 ATR" if small else None)
    return None

def close_location(f15, ctx):
    """Close Location: நேத்து high கிட்ட close ஆனா CE மட்டும், low கிட்ட ஆனா PE மட்டும். 9:45-க்கு அப்புறம் முதல் 30 நிமிஷ range உடைஞ்சா entry.  Target 1.5R"""
    ph, pl, pc = ctx["prev"]; atr = ctx["atr"]; pos = (pc - pl) / (ph - pl) if ph > pl else 0.5
    dd = 1 if pos >= 0.85 else -1 if pos <= 0.15 else 0
    if not dd or len(f15) < 2 or ph - pl > 1.2 * atr:     # not after a very big day
        return None
    hi = max(z[2] for z in f15[:2]); lo = min(z[3] for z in f15[:2]); ex = dict(k="target", r=1.5, chk=(720, 0.3))
    for z in f15[2:]:
        if z[0] > 630:
            return None
        if dd == 1 and z[4] > hi:
            return dict(key="cl", t=z[0] + 15, side=1, slf=lambda e, v=max(lo, z[4] - 0.5 * atr): v, exit=ex)
        if dd == -1 and z[4] < lo:
            return dict(key="cl", t=z[0] + 15, side=-1, slf=lambda e, v=min(hi, z[4] + 0.5 * atr): v, exit=ex)
        if (dd == 1 and z[4] < lo) or (dd == -1 and z[4] > hi):
            return None
    return None

def pivot_retest(b, f15, ctx):
    """Pivot Retest PE: pivot-க்கு கீழ போய், திரும்ப pivot-ஐ தொட்டு, கீழ close ஆனா PE.  SL பின்னாடியே வரும்"""
    ph, pl, pc = ctx["prev"]; atr = ctx["atr"]; pv = (ph + pl + pc) / 3; bd = None
    for i in range(1, len(f15)):
        z = f15[i]
        if z[0] + 15 > 780:
            return None
        if bd is None:
            if z[0] >= 570 and z[4] < pv and f15[i - 1][4] > pv:
                bd = i
            continue
        if z[4] > pv + 0.1 * atr:
            bd = None; continue
        if z[2] >= pv - 0.05 * atr and z[4] < pv:
            px = next((x[1] for x in b if x[0] >= z[0] + 15), b[-1][4])
            skip = "yesterday closed in bottom 20%" if (pc - pl) / (ph - pl) <= 0.20 else "price above day open" if px > b[0][1] else None
            top = max(y[2] for y in f15[bd:i + 1]) + 0.05 * atr
            return dict(key="piv", t=z[0] + 15, side=-1, slf=lambda e: top, exit=dict(k="trail", start=0.5, dist=0.5 * atr), skip=skip)
    return None

def midday_breakout(b, f15, ctx):
    """Midday Breakout: 12:15-க்கு மேல 15 நிமிஷ candle இன்னைக்கு high / low-ஐ தாண்டி close ஆனா அந்த பக்கம்.  2 மணி நேரம், 3:00 வரை"""
    atr, pc = ctx["atr"], ctx["prev"][2]; em = ema(ctx["ema"], [z[4] for z in f15])
    for i in range(1, len(f15)):
        z = f15[i]
        if z[0] < 735:
            continue
        if z[0] > 840:
            return None
        hi = max(y[2] for y in f15[:i]); lo = min(y[3] for y in f15[:i]); e21, e55 = em[i]
        s = 1 if (z[4] > hi and e21 > e55) else -1 if (z[4] < lo and e21 < e55) else 0
        if s:
            far = min(lo, z[3]) if s > 0 else max(hi, z[2]); gap = (b[0][1] - pc) / pc
            return dict(key="mid", t=z[0] + 15, side=s, slf=lambda e: max(far, e - 0.4 * atr) if s > 0 else min(far, e + 0.4 * atr),
                        exit=dict(k="time", hold=120, cap=900), skip="gap against the trade" if s * gap < -0.002 else None)
    return None

def vwap_reclaim(f15, ctx):
    """VWAP Reclaim CE: 4 candle சராசரிக்கு கீழ, அப்புறம் ஒரு candle மேல close ஆனா CE.  முன்னாடி வேற signal வந்திருந்தா வேண்டாம்"""
    atr = ctx["atr"]; cum = 0; avg = []
    for k, z in enumerate(f15):
        cum += (z[2] + z[3] + z[4]) / 3; avg.append(cum / (k + 1))
    for k in range(5, len(f15)):
        z = f15[k]
        if z[0] < 660:
            continue
        if z[0] > 870:
            return None
        if all(f15[j][4] < avg[j] for j in range(k - 4, k)) and z[4] > avg[k] and z[4] > f15[k - 1][2]:
            low = min(y[3] for y in f15[max(0, k - 5):k + 1]) - 0.05 * atr
            return dict(key="vwap", t=z[0] + 15, side=1, slf=lambda e: low, exit=dict(k="trail", start=1, dist=0.3 * atr))
    return None

def expiry_momentum(b, upto, ctx):
    """Expiry Momentum: expiry நாள் 1:00 மணிக்கு NIFTY எந்த பக்கம் 0.2 ATR போயிருக்கோ அந்த பக்கம்.  3:14 வரை (15:15 candle சில நாள் வராது)"""
    if not ctx["expiry"] or upto < 780 or not b:
        return None
    atr = ctx["atr"]; f = [x for x in agg(b, 5) if x[0] < 780]
    if not f or f[-1][0] != 775:
        return None
    avg = sum((z[2] + z[3] + z[4]) / 3 for z in f) / len(f); c = f[-1][4]; mv = c - b[0][1]
    s = 1 if (mv > 0.2 * atr and c > avg) else -1 if (mv < -0.2 * atr and c < avg) else 0
    if not s or s == 1 and ctx["trend"] != "up":
        return None
    return dict(key="exp", t=780, side=s, slf=lambda e: e - s * 0.2 * atr, exit=dict(k="eod", eod=914))

def big_candle(b, upto):
    """Big Candle Scalp: 10:15-1:00, சராசரியை விட 3.2 மடங்கு பெரிய 5 நிமிஷ candle வந்தா அந்த பக்கம்.  SL 30, target 50, 1 மணி நேரம்"""
    f = agg(b, 5, upto); k = 25500 / b[0][1]
    for q in range(12, min(45, len(f))):
        z = f[q]; rg = z[2] - z[3]; av = sum(y[2] - y[3] for y in f[q - 12:q]) / 12
        if rg * k < 25 or rg < 3.2 * av:
            continue
        pos = (z[4] - z[3]) / rg; s = 1 if pos >= 0.75 else -1 if pos <= 0.25 else 0
        if s:
            return dict(key="burst", t=z[0] + 5, side=s, kk=k, slf=lambda e: e - s * 30 / k, exit=dict(k="target", r=5 / 3))
    return None

def counter_trend(b, ctx):
    """Counter Trend: trend-க்கு எதிரா நேத்து பெரிய candle + அதே பக்கம் gap, இன்னைக்கு open-ல இருந்து 0.4 ADR போனா அந்த பக்கம்.  SL 70"""
    q = ctx["last"]
    if not q:
        return None
    o = b[0][1]; adr = q["adr"]; body = q["pc"] - q["po"]; g = o - q["pc"]; k = 25500 / o
    s = 1 if (q["pc"] < q["m20"] and body > .3 * adr and g > .1 * adr) else -1 if (q["pc"] > q["m20"] and body < -.3 * adr and g < -.1 * adr) else 0
    if s:
        lv = o + s * .4 * adr
        for x in b:
            if 556 <= x[0] < 780 and (x[2] >= lv if s > 0 else x[3] <= lv):
                return dict(key="n3", t=x[0] + 1, side=s, slf=lambda e: e - s * 70 / k, exit=dict(k="eod", eod=909))
    return None

def strong_close(q):
    """1 = yesterday closed near its high, -1 = near its low"""
    pos = (q["c1"] - q["lo"]) / max(q["hi"] - q["lo"], 1) - .5
    return 1 if pos > .2 else -1 if pos < -.2 else 0

def price_at(b, m, upto):
    """last price before minute m, once that minute has come"""
    return [x for x in b if x[0] < m][-1][4] if upto >= m else None

def new_sig(key, t, s, atr):
    w = min(.35 * atr, 100)                               # SL 0.35 ATR
    return dict(key=key, t=t, side=s, w=w, slf=lambda e: e - s * w, exit=dict(k="new"))

def quiet_day(b, ctx):
    """Quiet Day Push: நேத்து சின்ன நாள் + ஓரத்துல close, இன்னைக்கு 1:00-க்குள்ள open-ல இருந்து 0.3 ATR போனா அந்த பக்கம்.  3 மணி நேரம்"""
    q, a, o = ctx["old"], ctx["atr"], b[0][1]; s = strong_close(q)
    if s and q["hi"] - q["lo"] < .7 * a:
        for x in b:
            if 556 <= x[0] < 780 and (x[2] - o >= .3 * a if s > 0 else o - x[3] >= .3 * a):
                return [new_sig("quiet", x[0] + 1, s, a)]
    return []

def u_turn(b, upto, ctx):
    """U-Turn 12:15: 5 நாளா விழுந்து, நேத்தும் பலவீனம், ஆனா இன்னைக்கு 12:15-க்கு மேல இருந்தா CE (எதிர் பக்கம் PE).  3:10 வரை"""
    q, a, o = ctx["old"], ctx["atr"], b[0][1]; p = price_at(b, 735, upto)
    if p is None:
        return []
    return [new_sig("uturn", 735, s, a) for s in (1, -1) if s * (o - q["c5"]) < -a and s * (q["c1"] - q["avg"]) < -.1 * a and s * (p - o) > .12 * a]

def big_gap(b, upto, ctx):
    """Big Gap Wake-up: 0.7 ATR-க்கு மேல gap, market கொஞ்ச நேரம் slow, அப்புறம் வேகமா போனா அந்த பக்கம்.  3:10 வரை"""
    q, a = ctx["old"], ctx["atr"]; out = []
    if abs(b[0][1] - q["c1"]) <= .7 * a:
        return out
    f = five([x for x in b if x[0] < 555 + (upto - 555) // 5 * 5]); speed = {}
    for i in f:
        r = range30(f, i)
        if i >= 5 and r is not None and q["norm"].get(i): speed[i] = r / q["norm"][i]
    for s in (1, -1):
        for i in range(12, 55):
            v = [speed[j] for j in range(max(5, i - 12), i - 5) if j in speed]
            if i in speed and i - 5 in f and v and speed[i] > 1.2 and sum(v) / len(v) < .9 and s * (f[i][3] - f[i - 5][0]) > .1 * a:
                out.append(new_sig("gapc" if s > 0 else "gapp", 560 + i * 5, s, a)); break
    return out

def morning_turn(b, upto, ctx):
    """Morning Turn: 10 நாளா விழுற market, நேத்து high கிட்ட close, இன்னைக்கு 9:45-க்கு open-க்கு மேல இருந்தா CE (எதிர் பக்கம் PE).  3 மணி நேரம்"""
    q, a, o = ctx["old"], ctx["atr"], b[0][1]; s = strong_close(q); p = price_at(b, 585, upto)
    if p is not None and s and s * q["oc10"] < -.28 * a and s * (p - o) > .05 * a:
        return [new_sig("morn", 585, s, a)]
    return []

# ================= எல்லா strategy-யும் சேர்த்து =================
def quiet_market(b, t, atr):
    x = [x for x in b if x[0] < t][-60:]
    return "கடைசி 1 மணி நேரம் market அமைதி" if x and max(y[2] for y in x) - min(y[3] for y in x) < QUIET * atr else None

def all_signals(b, upto, ctx, pdh_times):
    """every signal of today known at minute `upto`. pdh_times: entry minutes of the PDH bot"""
    if not b:
        return []
    f15 = agg(b, 15, upto)
    fc, cl = first_15m(b, upto, ctx), close_location(f15, ctx)
    pm = min([x for x in (pivot_retest(b, f15, ctx), midday_breakout(b, f15, ctx)) if x], key=lambda x: x["t"], default=None)      # ரெண்டுல முதல்ல வர்றது மட்டும்
    vw = vwap_reclaim(f15, ctx)
    if vw and min([x["t"] for x in (fc, cl, pm) if x] + list(pdh_times) + [9999]) <= vw["t"]:
        vw["skip"] = "another setup signalled earlier today"
    first = [x for x in (fc, cl, pm, expiry_momentum(b, upto, ctx), vw) if x]
    for s in first:
        s["skip"] = s.get("skip") or quiet_market(b, s["t"], ctx["atr"])
    rest = [x for x in (big_candle(b, upto), counter_trend(b, ctx)) if x] + quiet_day(b, ctx) + u_turn(b, upto, ctx) + big_gap(b, upto, ctx) + morning_turn(b, upto, ctx)
    return first + [dict(s, skip=None) for s in rest]

def pdh_skip(b, t, atr):
    """PDH bot: no entry at the very edge (2%) of today's range"""
    x = [x for x in b if x[0] < t["em"]]
    if x:
        hi = max(y[2] for y in x); lo = min(y[3] for y in x); pos = (t["e"] - lo) / max(hi - lo, 1e-9)
        if (t["side"] < 0 and pos <= 0.02) or (t["side"] > 0 and pos >= 0.98):
            return "entry at the day's extreme (chasing)"
    return quiet_market(b, t["em"], atr)

# ================= EXIT: entry-ல இருந்து ஒவ்வொரு நிமிஷமா நடந்து பார்க்கிறது =================
def sell_minute(key, t):
    """இந்த நேரத்துக்கு வித்துடணும்"""
    return {"mid": min(t + 120, 900), "n3": 909, "exp": 914, "quiet": min(t + 180, 910), "morn": min(t + 180, 910),
            "uturn": 910, "gapc": 910, "gapp": 910, "burst": t + 60}.get(key, 912)

def simulate(b, sig, last_px=None):
    """{state: pending / open / closed / invalid, entry, sl, csl = SL now, R, tg, moves = [(minute, new SL)], t_out, exit, why}"""
    if sig["key"] in NEW:
        return sim_new(b, sig, last_px)
    t, s, X = sig["t"], sig["side"], sig["exit"]; bb = [x for x in b if x[0] >= t]; e = bb[0][1] if bb else last_px
    if e is None:
        return None
    sl = sig["slf"](e); R = (e - sl) * s; r = dict(entry=e, sl=sl, csl=sl, R=R, moves=[], tg=None)
    if sig["key"] == "burst":
        return sim_burst(bb, sig, r)
    if not bb:
        return dict(r, state="pending")
    if R <= 0:
        return dict(r, state="invalid")
    csl, best, eod = sl, e, X.get("eod", 912); end = min(t + X["hold"], X["cap"]) if X["k"] == "time" else None
    tg = r["tg"] = e + s * X["r"] * R if X["k"] == "target" else None
    done = lambda m, px, why: dict(r, state="closed", csl=csl, t_out=m, exit=px, why=why)
    for m, o, h, l, c in bb:
        if (l <= csl) if s > 0 else (h >= csl):
            return done(m, csl, "TRAIL" if csl != sl else "SL")
        best = max(best, h) if s > 0 else min(best, l)
        if tg and (h >= tg if s > 0 else l <= tg):
            return done(m, tg, "TARGET")
        if X["k"] == "trail" and (best - e) * s >= X["start"] * R and (best - s * X["dist"] - csl) * s > 0:
            csl = best - s * X["dist"]; r["moves"].append((m, csl))
        if X.get("chk") and m == X["chk"][0] and (c - e) * s < X["chk"][1] * R:
            return done(m, c, "12:00")
        if end and m >= end:
            return done(m, o, "TIME")
        if m >= eod:
            return done(m, c, "EOD")
    return dict(r, state="open", csl=csl)

def sim_burst(bb, sig, r):
    """Big Candle Scalp: SL 30, target 50, 60 minutes"""
    s, k, e, sl = sig["side"], sig["kk"], r["entry"], r["sl"]; tg = r["tg"] = e + s * 50 / k
    if not bb:
        return dict(r, state="pending")
    for m, o, h, l, c in bb:
        if (l <= sl) if s > 0 else (h >= sl):
            return dict(r, state="closed", t_out=m, exit=sl if s * (o - sl) > 0 else o, why="SL")
        if (h >= tg) if s > 0 else (l <= tg):
            return dict(r, state="closed", t_out=m, exit=tg, why="TARGET")
        if m >= sig["t"] + 60:
            return dict(r, state="closed", t_out=m, exit=c, why="TIME")
    return dict(r, state="open")

def sim_new(b, sig, last_px=None):
    """Quiet Day, U-Turn, Big Gap, Morning Turn: SL 0.35 ATR; +0.3 ATR லாபம் வந்ததும் SL entry-க்கு (U-Turn-க்கு இல்ல)"""
    s, w, key = sig["side"], sig["w"], sig["key"]; bb = [x for x in b if x[0] >= sig["t"]]; e = bb[0][1] if bb else last_px
    if e is None:
        return None
    r = dict(entry=e, sl=e - s * w, csl=e - s * w, R=w, moves=[], tg=None)
    if not bb:
        return dict(r, state="pending")
    end = sell_minute(key, sig["t"]) - (key in ("quiet", "morn") and sig["t"] + 180 <= 910); st = -w; best = 0.
    for m, o, h, l, c in bb:
        ad, fv, op = (l - e, h - e, o - e) if s > 0 else (e - h, e - l, e - o)
        if ad <= st:
            p = st if m == sig["t"] else min(st, op)
            return dict(r, csl=e + s * st, state="closed", t_out=m + 1, exit=e + s * p, why="BE" if st == 0 else "SL")
        best = max(best, fv)
        if key != "uturn" and st < 0 and best >= w * .3 / .35:
            st = 0.; r["moves"].append((m + 1, e))
        if m >= end:
            return dict(r, csl=e + s * st, state="closed", t_out=m + 1, exit=c, why="TIME" if key in ("quiet", "morn") else "EOD")
    return dict(r, csl=e + s * st, state="open")

# ================= dashboard-க்கு: இந்த strategy இன்னைக்கு வர வாய்ப்பு இருக்கா? =================
WINDOW = dict(pdh=(570, 870), fc=(570, 660), cl=(585, 645), piv=(585, 780), mid=(735, 840), vwap=(660, 870), exp=(780, 780),
              morn=(585, 585), quiet=(556, 780), uturn=(735, 735), gapc=(620, 830), burst=(620, 780), n3=(556, 780))

def possible(key, b, ctx):
    a, q, d = ctx["atr"], ctx["old"], ctx["last"]; o = b[0][1]; ph, pl, pc = ctx["prev"]; m = b[-1][0] + 1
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
    s = strong_close(q)
    if key == "quiet": return bool(s) and q["hi"] - q["lo"] < .7 * a
    if key == "morn": return bool(s) and s * q["oc10"] < -.28 * a
    if key == "gapc": return abs(o - q["c1"]) > .7 * a
    if key == "uturn": return any(z * (o - q["c5"]) < -a and z * (q["c1"] - q["avg"]) < -.1 * a for z in (1, -1))
    return True
