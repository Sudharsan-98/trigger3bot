# First-candle retest strategy (NIFTY 50) - separate from the PDH/PDL engine.
# Rules (backtested 2015-2026, research/first5m_user.py + research/bot_plus_fc.py):
#  1. First 5-min candle (9:15-9:20): high H, low L, colour.
#  2. Break = first 5-min CLOSE above H (CE) or below L (PE). It must be the 9:20 or 9:25 candle,
#     and in the same direction as the first candle's colour (green -> CE, red -> PE).
#  3. Do NOT enter on the break. Wait up to 30 min (after the break candle closes) for price to come back
#     to the broken level (+-10 pts). Entry = that retest. If SL level is hit first -> no trade.
#  4. SL = broken level -+5 pts. Target = 3 x risk. Else exit at 3:15.
# Point values are for NIFTY 25,000 and scale with price (K = first open / 25000).
# bars: today's bars of ANY size (1-min live, 5-min in backtest), dict(o,h,l,c,m) with m = bar start minute.

FC_LOTS = 3          # risk per trade ~15 NIFTY pts -> 3 lots ~= one PDH-bot trade
RR = 3
BUF, ZONE = 5, 10    # SL beyond level, retest zone
MIN_R, MAX_R = 10, 60
WAIT = 30            # minutes to wait for the retest
EOD = 915


def five(bars):
    out = []
    for b in bars:
        k = 555 + (b["m"] - 555) // 5 * 5
        if out and out[-1]["m"] == k:
            g = out[-1]; g["h"] = max(g["h"], b["h"]); g["l"] = min(g["l"], b["l"]); g["c"] = b["c"]; g["end"] = b["m"] + b.get("step", 1)
        else:
            out.append(dict(o=b["o"], h=b["h"], l=b["l"], c=b["c"], m=k, end=b["m"] + b.get("step", 1)))
    return out


def fc_day(bars, step=1):
    """Returns a dict describing today's first-candle trade state (or None if no setup).
    state: 'wait' (break seen, waiting retest), 'cancel' (no retest / SL first), 'open', 'closed'."""
    if not bars:
        return None
    for b in bars:
        b.setdefault("step", step)
    f5 = [x for x in five(bars) if x["end"] >= x["m"] + 5]          # completed 5-min candles only
    if not f5 or f5[0]["m"] != 555:
        return None
    first = f5[0]; H, L = first["h"], first["l"]
    K = first["o"] / 25000
    col = 1 if first["c"] > first["o"] else -1 if first["c"] < first["o"] else 0
    brk = None
    for x in f5[1:3]:                                                 # 9:20 and 9:25 candles only
        if x["c"] > H: brk = (1, x); break
        if x["c"] < L: brk = (-1, x); break
    if brk is None:
        return None
    s, bx = brk
    lv = H if s > 0 else L
    r = dict(side=s, lv=lv, H=H, L=L, bm=bx["m"], ready_m=bx["m"] + 5, K=K, col=col,
             sl=lv - s * BUF * K, zone=lv + s * ZONE * K, nm="firstCandle")
    if col != s:
        r["state"] = "skip"; r["why"] = "colour"
        return r
    start, end = r["ready_m"], r["ready_m"] + WAIT
    r["state"] = "wait"; r["until"] = end
    ent = None; fi = None
    for i, x in enumerate(bars):
        if x["m"] < start:
            continue
        if x["m"] >= end:
            break
        if (s > 0 and x["l"] <= r["sl"]) or (s < 0 and x["h"] >= r["sl"]):
            r["state"] = "cancel"; r["why"] = "SL first"; r["xm"] = x["m"]
            return r
        if (s > 0 and x["l"] <= r["zone"]) or (s < 0 and x["h"] >= r["zone"]):
            z = r["zone"]
            ent = z if ((s > 0 and x["o"] > z) or (s < 0 and x["o"] < z)) else x["o"]
            fi = i
            break
    if ent is None:
        last = bars[-1]["m"] + bars[-1]["step"]
        if last >= end:
            r["state"] = "cancel"; r["why"] = "no retest"; r["xm"] = end
        return r
    R = (ent - r["sl"]) * s
    if R < MIN_R * K or R > MAX_R * K:
        r["state"] = "cancel"; r["why"] = "risk"; r["xm"] = bars[fi]["m"]
        return r
    t2 = ent + s * RR * R
    r.update(state="open", e=ent, R=R, t2=t2, em=bars[fi]["m"], lots=FC_LOTS)
    for j in range(fi, len(bars)):
        x = bars[j]
        if (s > 0 and x["l"] <= r["sl"]) or (s < 0 and x["h"] >= r["sl"]):
            r.update(state="closed", why="SL", xm=x["m"] + x["step"], x=r["sl"]); break
        if j > fi and ((s > 0 and x["h"] >= t2) or (s < 0 and x["l"] <= t2)):
            r.update(state="closed", why="TARGET", xm=x["m"] + x["step"], x=t2); break
        if x["m"] >= EOD:
            r.update(state="closed", why="EOD", xm=x["m"] + x["step"], x=x["c"]); break
    if r["state"] == "closed":
        r["pts"] = (r["x"] - ent) * s
    return r
