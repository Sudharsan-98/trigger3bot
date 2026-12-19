# v2 setups (NIFTY Setup Rules v7) - one day's logic, shared by the backtest and the live bot.
# Input: today's COMPLETED 1-min bars [(m, o, h, l, c)] (m = minute of day, 555 = 9:15) and a context dict built
# only from earlier days. Nothing here looks at bars after "now".
# Setups here: First 15m PE, Close Location, Pivot Retest PE, Midday Breakout, VWAP Reclaim CE, Expiry Momentum.
# PDH bot stays in pdh_engine.py; its range-extreme filter + the portfolio rules are here too.
import collections, os

COST = 5            # charges per trade in NIFTY points (only for reports)
MAX_OPEN = 1        # v8e: one trade at a time
# ---- Rules v8e+ (19 Dec 2026; backtest 2023-Dec 2026, 400 ITM, Rs 300/trade: Rs 9.4L, DD -37k, worst day -10k) ----
S4 = ("pdh", "fc", "vwap", "mid")          # these 4 setups get S4_LOTS lots, the rest 1 lot
S4_LOTS = int(os.environ.get("S4_LOTS") or 1)   # backtest used 2; start 1 lot while capital is small
LATE = 840                                 # no new entry at/after 14:00
MAX_TRADES = 3                             # max 3 trades a day
CAP_PTS = 100                              # option loss cap Rs 5,000 per lot ~ 100 NIFTY points -> SL never wider
MONTH_STOP_PER_LOT = 6000                  # stop for the month at -Rs 6,000 x S4 lots (Rs 12k at 2 lots)
# exit overlays on top of each setup's own exit (be = after +x ATR, back at entry -> exit; sl = max SL in ATR;
# ts = (minutes, x ATR): not +x ATR after that long -> exit)
OVL = {"pdh": dict(be=0.4, sl=0.3, ts=(90, 0.1)), "mid": dict(be=0.4), "fc": dict(ts=(90, 0.1))}

MIN_DTE = 4         # buy the option of an expiry at least 4 calendar days away (v7)
QUIET = 0.15        # v7: skip if the 60 min before entry moved less than 0.15 ATR
CL_CHECK = (720, 0.3)   # v7: Close Location - at 12:00 exit if the trade is not at +0.3R
NAMES = {"pdh": "PDH bot", "fc": "First 15m PE", "cl": "Close Location", "piv": "Pivot Retest",
         "mid": "Midday Breakout", "vwap": "VWAP Reclaim CE", "exp": "Expiry Momentum"}

def agg(b, step, upto=None):
    """1-min bars -> step-min candles [start, o, h, l, c]. upto = first minute NOT yet completed: drops a
    candle that is still forming (live)."""
    g = collections.OrderedDict()
    for m, o, h, l, c in b:
        k = 555 + (m - 555) // step * step
        if k in g:
            x = g[k]; x[2] = max(x[2], h); x[3] = min(x[3], l); x[4] = c
        else:
            g[k] = [k, o, h, l, c]
    out = list(g.values())
    if upto is not None:
        out = [x for x in out if x[0] + step <= upto]
    return out

# ---------------- context from earlier days ----------------
def make_ctx(days, D, ema_prev, is_expiry):
    """days: {date: (high, low, close)} of full earlier sessions (computed from 1-min bars, 9:15-15:29).
    ema_prev: (ema21, ema55) on 15-min closes at the end of the previous session. Returns None if history short."""
    DL = [d for d in sorted(days) if d < D]
    if len(DL) < 21:
        return None
    tr = [max(days[DL[j]][0] - days[DL[j]][1], abs(days[DL[j]][0] - days[DL[j - 1]][2]), abs(days[DL[j]][1] - days[DL[j - 1]][2]))
          for j in range(len(DL) - 14, len(DL))]
    atr = sum(tr) / 14
    return dict(D=D, prev=days[DL[-1]], atr=atr, ema=ema_prev, expiry=is_expiry)

def regime(closes):
    """closes: daily closes up to and including the previous day (oldest first, >= 22). 'up' / 'down' / 'range'."""
    ema = None
    for c in closes[:-1]:
        ema = c if ema is None else ema + (c - ema) * 2 / 21
    pc = closes[-1]; r = pc / closes[-21] - 1
    return "up" if r > 0.02 and pc > ema else "down" if r < -0.02 and pc < ema else "range"

def ema_update(e, closes):
    e21, e55 = e if e else (None, None)
    out = []
    for c in closes:
        e21 = c if e21 is None else e21 + (c - e21) * 2 / 22
        e55 = c if e55 is None else e55 + (c - e55) * 2 / 56
        out.append((e21, e55))
    return out

# ---------------- setups ----------------
def _pivot(f, prev, atr):
    ph, pl, pc = prev; P = (ph + pl + pc) / 3; bd = None
    for i in range(1, len(f)):
        z = f[i]
        if z[0] + 15 > 780 and bd is None:
            return None
        if bd is None:
            if z[0] >= 570 and z[4] < P and f[i - 1][4] > P:
                bd = i
            continue
        if z[4] > P + 0.1 * atr:
            bd = None; continue
        if z[0] + 15 > 780:
            return None
        if z[2] >= P - 0.05 * atr and z[4] < P:
            return dict(t=z[0] + 15, side=-1, slf=lambda ent, bd=bd, i=i: max(y[2] for y in f[bd:i + 1]) + 0.05 * atr)
    return None

def _midday(f, emas, atr):
    for i in range(1, len(f)):
        z = f[i]
        if z[0] < 735:
            continue
        if z[0] > 840:
            return None
        hi = max(y[2] for y in f[:i]); lo = min(y[3] for y in f[:i]); a, b = emas[i]
        s = 1 if (z[4] > hi and a > b) else -1 if (z[4] < lo and a < b) else 0
        if s:
            dl = min(y[3] for y in f[:i + 1]); dh = max(y[2] for y in f[:i + 1])
            return dict(t=z[0] + 15, side=s, slf=lambda ent, s=s, dl=dl, dh=dh: max(dl, ent - 0.4 * atr) if s > 0 else min(dh, ent + 0.4 * atr))
    return None

def _first15(b, upto, prev, atr):
    """returns (raw signal or None, skip reason). Raw = signal before the 'range at entry' filter."""
    if not b:
        return None
    o0 = b[0][1]; pc = prev[2]
    if (o0 - pc) / (o0 / 25000) < -30:
        return None                                   # gap down > 30 pts: no setup
    f = agg(b, 5, upto)
    if len(f) < 3:
        return None
    hi = max(z[2] for z in f[:3]); lo = min(z[3] for z in f[:3])
    if hi - lo > 0.3 * atr:
        return None
    sd = 0
    for z in f[3:]:
        if z[0] > 660:
            return None
        if sd == 0:
            sd = 1 if z[4] > hi else -1 if z[4] < lo else 0; continue
        if (sd == 1 and z[4] < lo) or (sd == -1 and z[4] > hi):
            return None
        lv = hi if sd == 1 else lo
        if (z[3] <= lv if sd == 1 else z[2] >= lv) and (z[4] > lv if sd == 1 else z[4] < lv):
            if sd == -1:
                return dict(t=z[0] + 5, side=-1, slf=lambda ent, hi=hi: hi, hi=hi)
            return None
    return None

def _close_loc(f, prev, atr):
    ph, pl, pc = prev
    pos = (pc - pl) / (ph - pl) if ph > pl else 0.5
    dd = 1 if pos >= 0.85 else -1 if pos <= 0.15 else 0
    if not dd or len(f) < 2:
        return None
    hi = max(z[2] for z in f[:2]); lo = min(z[3] for z in f[:2])
    for k in range(2, len(f)):
        z = f[k]
        if z[0] > 630:                   # entry at the next candle open, 10:45 at the latest (Rules v6)
            return None
        if dd == 1 and z[4] > hi:
            return dict(t=z[0] + 15, side=1, slf=lambda ent, v=max(lo, z[4] - 0.5 * atr): v)
        if dd == -1 and z[4] < lo:
            return dict(t=z[0] + 15, side=-1, slf=lambda ent, v=min(hi, z[4] + 0.5 * atr): v)
        if (dd == 1 and z[4] < lo) or (dd == -1 and z[4] > hi):
            return None
    return None

def _expiry(b, upto, atr, reg):
    if upto < 780 or not b:
        return None
    o = b[0][1]; f = [x for x in agg(b, 5) if x[0] < 780]
    if not f or f[-1][0] != 775:
        return None
    avg = sum((z[2] + z[3] + z[4]) / 3 for z in f) / len(f); c = f[-1][4]; mv = c - o
    s = 1 if (mv > 0.2 * atr and c > avg) else -1 if (mv < -0.2 * atr and c < avg) else 0
    if s == 1 and reg != "up":
        s = 0
    if not s:
        return None
    return dict(t=780, side=s, slf=lambda ent, s=s: ent - s * 0.2 * atr)

def _vwap(f, atr):
    cum = 0; avg = []
    for k, z in enumerate(f):
        cum += (z[2] + z[3] + z[4]) / 3; avg.append(cum / (k + 1))
    for k in range(5, len(f)):
        z = f[k]
        if z[0] < 660:
            continue
        if z[0] > 870:
            return None
        if all(f[j][4] < avg[j] for j in range(k - 4, k)) and z[4] > avg[k] and z[4] > f[k - 1][2]:
            lo6 = min(y[3] for y in f[max(0, k - 5):k + 1])
            return dict(t=z[0] + 15, side=1, slf=lambda ent, v=lo6 - 0.05 * atr: v)
    return None

def v7_skip(b, t_in, side, atr, reg):
    """v7 rules for every setup (PDH bot too): skip a quiet market."""
    # rule 1 (no PE in 20-day up-trend) removed 16 Dec 2026: on 2024-26 it cut profit every year (+59k without it)
    l60 = [x for x in b if x[0] < t_in][-60:]
    if l60 and max(x[2] for x in l60) - min(x[3] for x in l60) < QUIET * atr:
        return "கடைசி 1 மணி நேரம் market அமைதி (move இல்லை)"
    return None

def signals(b, upto, ctx, reg, pdh_raw_times=()):
    """All v2 signals known with bars completed before minute `upto`.
    Returns (signals, raw): signals = trades to take (after skip filters), raw = {setup: minute} of every raw signal
    (also the skipped ones; VWAP needs them). Each signal: dict(key, side, t, slf, exit, skip=None|reason)."""
    atr, prev = ctx["atr"], ctx["prev"]
    f15 = agg(b, 15, upto)
    out, raw = [], {}
    o = b[0][1] if b else None
    ph, pl, pc = prev
    gap = (o - pc) / pc if o else 0
    # 2. First 15m PE
    s = _first15(b, upto, prev, atr)
    if s:
        raw["fc"] = s["t"]
        before = [x for x in b if x[0] < s["t"]]
        s.update(key="fc", exit=dict(k="eod"))
        if max(x[2] for x in before) - min(x[3] for x in before) < 0.3 * atr:
            s["skip"] = "day range < 0.3 ATR"
        out.append(s)
    # 3. Close Location
    s = _close_loc(f15, prev, atr)
    if s:
        raw["cl"] = s["t"]; s.update(key="cl", exit=dict(k="target", r=1.5, chk=CL_CHECK)); out.append(s)
    # 4/5. Pivot Retest PE / Midday Breakout - only the first of the two each day
    emas = ema_update(ctx["ema"], [z[4] for z in f15])
    piv = _pivot(f15, prev, atr); mid = _midday(f15, emas, atr)
    if piv: piv["key"] = "piv"
    if mid: mid["key"] = "mid"
    cand = [x for x in (piv, mid) if x]
    if cand:
        s = min(cand, key=lambda x: x["t"])
        raw[s["key"]] = s["t"]
        if s["key"] == "piv":
            s["exit"] = dict(k="trail", start=0.5, dist=0.5 * atr)
            entry_px = next((x[1] for x in b if x[0] >= s["t"]), b[-1][4] if b else 0)
            if (pc - pl) / (ph - pl) <= 0.20:
                s["skip"] = "yesterday closed in bottom 20%"
            elif o and entry_px > o:
                s["skip"] = "price above day open"
        else:
            s["exit"] = dict(k="time", hold=120, cap=900)   # v8e: exit by 15:00
            if (s["side"] > 0 and gap < -0.002) or (s["side"] < 0 and gap > 0.002):
                s["skip"] = "gap against the trade"
        out.append(s)
    # 7. Expiry Momentum
    if ctx["expiry"]:
        s = _expiry(b, upto, atr, reg)
        if s:
            s.update(key="exp", exit=dict(k="eod", eod=915)); out.append(s)
    # 6. VWAP Reclaim CE - only if no setup 1-5 gave a signal (even a skipped one) before it
    s = _vwap(f15, atr)
    if s:
        first = min([v for k, v in raw.items() if k in ("fc", "cl", "piv", "mid")] + list(pdh_raw_times) + [9999])
        s.update(key="vwap", exit=dict(k="trail", start=1, dist=0.3 * atr))
        if first <= s["t"]:
            s["skip"] = "another setup signalled earlier today"
            s["silent"] = True
        out.append(s)
    for s in out:
        s.setdefault("skip", None); s["lots"] = 1
        if not s["skip"] and not s.get("silent"):
            s["skip"] = v7_skip(b, s["t"], s["side"], atr, reg)
    return out, raw

def pdh_skip(b, t):
    """PDH bot filter: entry price at the extreme 2% of the day range so far."""
    before = [x for x in b if x[0] < t["em"]]
    if not before:
        return None
    hi = max(x[2] for x in before); lo = min(x[3] for x in before)
    pos = (t["e"] - lo) / max(hi - lo, 1e-9)
    if (t["side"] < 0 and pos <= 0.02) or (t["side"] > 0 and pos >= 0.98):
        return "entry at the day's extreme (chasing)"
    return None

# ---------------- exits ----------------
def simulate(b, sig, last_px=None):
    """Walk the 1-min bars from the entry minute. Returns dict(state 'pending'|'open'|'closed', entry, sl, csl, R,
    t_out, exit, why, moves=[(minute, new_sl)])."""
    t = sig["t"]; s = sig["side"]; bb = [x for x in b if x[0] >= t]
    if not bb:
        ent = last_px if last_px is not None else (b[-1][4] if b else None)
        if ent is None:
            return None
        sl = sig["slf"](ent)
        return dict(state="pending", entry=ent, sl=sl, csl=sl, R=(ent - sl) * s, moves=[])
    ent = bb[0][1]; sl = sig["slf"](ent); R = (ent - sl) * s
    if R <= 0:
        return dict(state="invalid", entry=ent, sl=sl, csl=sl, R=R, moves=[])
    X = sig["exit"]; csl = sl; best = ent; eod = X.get("eod", 912); moves = []
    tex = min(t + X["hold"], X["cap"]) if X["k"] == "time" else None
    tg = ent + s * X["r"] * R if X["k"] == "target" else None
    for m, o, h, l, c in bb:
        if (s > 0 and l <= csl) or (s < 0 and h >= csl):
            return dict(state="closed", entry=ent, sl=sl, csl=csl, R=R, t_out=m, exit=csl, why="TRAIL" if csl != sl else "SL", moves=moves, tg=tg)
        best = max(best, h) if s > 0 else min(best, l)
        if tg and ((s > 0 and h >= tg) or (s < 0 and l <= tg)):
            return dict(state="closed", entry=ent, sl=sl, csl=csl, R=R, t_out=m, exit=tg, why="TARGET", moves=moves, tg=tg)
        if X["k"] == "trail" and (best - ent) * s >= X["start"] * R:
            nl = best - s * X["dist"]
            if (nl - csl) * s > 0:
                csl = nl; moves.append((m, csl))
        if X.get("chk") and m == X["chk"][0] and (c - ent) * s < X["chk"][1] * R:
            return dict(state="closed", entry=ent, sl=sl, csl=csl, R=R, t_out=m, exit=c, why="12:00", moves=moves, tg=tg)
        if tex and m >= tex:
            return dict(state="closed", entry=ent, sl=sl, csl=csl, R=R, t_out=m, exit=o, why="TIME", moves=moves, tg=tg)
        if m >= eod:
            return dict(state="closed", entry=ent, sl=sl, csl=csl, R=R, t_out=m, exit=c, why="EOD", moves=moves, tg=tg)
    return dict(state="open", entry=ent, sl=sl, csl=csl, R=R, moves=moves, tg=tg, last=bb[-1][4])

def take_or_skip(new_t, open_intervals):
    """max-2 rule: open_intervals = [(t_in, t_out or None)] of trades already taken today."""
    n = sum(1 for a, z in open_intervals if a <= new_t and (z is None or new_t < z))
    return n < MAX_OPEN


# ---------------- Rules v8e+ : exit overlays + portfolio rules ----------------
def sl_limit(key, atr):
    """widest SL allowed (NIFTY points) for a setup"""
    lim = CAP_PTS
    o = OVL.get(key, {})
    if o.get("sl"):
        lim = min(lim, o["sl"] * atr)
    return lim

def overlay(b, it, atr):
    """Replay the 1-min bars from the entry. Returns None, or (minute, exit_price, why) if a v8e exit rule fires BEFORE
    the setup's own exit (it['t_out'], None while the trade is still open)."""
    cfg = OVL.get(it["key"], {}); s = it["side"]; ent = it["entry"]; best = 0.0
    lim = sl_limit(it["key"], atr); end = it.get("t_out")
    for m, o, h, l, c in b:
        if m < it["t_in"]:
            continue
        if end is not None and m >= end:
            break
        adv = (ent - l) if s > 0 else (h - ent); fav = (h - ent) if s > 0 else (ent - l)
        if adv >= lim:
            return m, ent - s * lim, "SL"
        if cfg.get("be") and best >= cfg["be"] * atr and adv >= 0.02 * atr:
            return m, ent - s * 0.02 * atr, "BE"
        best = max(best, fav)
        ts = cfg.get("ts")
        if ts and m - it["t_in"] >= ts[0] and best < ts[1] * atr:
            return m, c, "NOGO"
    return None

def model_pnl(pts, mins_held, lots):
    """option Rs for a NIFTY move (400 ITM model of the backtest: delta 0.77, decay 0.04/min, Rs 300 costs)"""
    return (pts * 0.77 - 0.04 * mins_held) * 65 * lots - 300

def lots_for(key, after_loss=False):
    n = S4_LOTS if key in S4 else 1
    return 1 if after_loss else n
