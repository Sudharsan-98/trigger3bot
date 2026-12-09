# PDH/PDL strategy engine (NIFTY 50, 15-min signals, 3-min entry).
# Exact port of the backtested engine (2023-2026, Dhan 3m data). Pure python, no API calls.
#
# days : dict  "YYYY-MM-DD" -> list of 3-min bars {o,h,l,c,m}  (m = bar START minute of day, 9:15 = 555)
# DL   : sorted list of trading days (only full sessions, >= 100 bars)

DEFAULT_Q = dict(near=30, nearRej=50, W=20, strong=0.5, buf=15, maxR=100, capR=80, last=870, maxtr=3,
                 bigM=2.5, minBody=0.3, rise=2, fcM=2.5, fcNear=30, tol=10, partial=True, oneSL=True, retest=True)

# final strategy settings (point values are for NIFTY 25,000 and get scaled by k)
FINAL = dict(oneSL=False, partial=False, be=1, maxtr=2, n=20, noBD=True, last=870, ts=1, vf=1,
             chop=4, room=1, mom2=1, bncL=1, sx=1, srRej=1, gapPE=1)
REGIME_SETUPS = {"rejH", "brkUp", "bncH", "bncL"}   # setups that only worked in some market periods
CORE_SETUPS = {"rejFC", "srRej"}                    # setups that worked in all 12 years
ALL_SETUPS = REGIME_SETUPS | CORE_SETUPS
ADAPTIVE = True        # regime setups ON only if they made money in the last 12 months (shadow run)
APLUS_F15 = 0.6        # A+ day: first 15m range > 0.6 x 20-day avg day range, or open below PDL -> 2 lots
GAP_LAST = 780         # gap-down PE: signal candle must close by 13:00
GAP_RR = 3             # gap-down PE target = 3R
SCALED = dict(minR=35, near=30, nearRej=50, buf=15, maxR=100, capR=80, fcNear=30, fo=40, nearL=15)

MONTH_STOP = -250   # stop trading for the month once month P&L (25k points, 1 lot, after costs) <= this
COST_PTS = 5        # charges per lot in points (Rs 210)
SETUP_NAME = {"brkUp": "PDH break (CE)", "bncH": "PDH bounce (CE)", "rejH": "PDH rejection (PE)",
              "rejFC": "First candle low rejection (PE)", "bncL": "PDL bounce (PE)", "srRej": "Range high rejection (PE)",
              "gapPE": "Gap-down breakdown (PE)"}


def agg(b, n):
    out = []
    st = 555
    for y in b:
        k = st + (y["m"] - st) // n * n
        g = out[-1] if out else None
        if g is None or g["s"] != k:
            g = dict(s=k, end=k + n, o=y["o"], h=y["h"], l=y["l"], c=y["c"], m=k)
            out.append(g)
        else:
            g["h"] = max(g["h"], y["h"]); g["l"] = min(g["l"], y["l"]); g["c"] = y["c"]
    return out


def month_k(days, DL, month):
    """price scale k for a month = average close of the 20 trading days before the month / 25000"""
    i0 = next((i for i, d in enumerate(DL) if d.startswith(month)), None)
    if i0 is None:
        i0 = len(DL)
    prev = DL[max(0, i0 - 20):i0]
    return sum(days[d][-1]["c"] for d in prev) / len(prev) / 25000


def range_levels(days, DL, i):
    """Range-high rejection levels for day DL[i] (uses only past days).
    Mother day = DL[i-2], else DL[i-3]: the first one whose high-low range contains the CLOSE of every day after it
    (up to yesterday). Levels = that mother day's high and low."""
    for q in (2, 3):
        if i - q < 0:
            continue
        M = days[DL[i - q]]
        mh = max(x["h"] for x in M); ml = min(x["l"] for x in M)
        if all(ml <= days[d][-1]["c"] <= mh for d in DL[i - q + 1:i]):
            return [mh, ml]
    return []


def params(k):
    Q = dict(DEFAULT_Q)
    Q.update(FINAL)
    for a, v in SCALED.items():
        Q[a] = v * k
    return Q


def aplus_lots(days, DL, i):
    """2 lots on 'A+ days' (big first 15m candle or open below PDL), else 1"""
    if i < 20:
        return 1
    b = days[DL[i]]; p = days[DL[i - 1]]
    rg = lambda bb: max(x["h"] for x in bb) - min(x["l"] for x in bb)
    avg = sum(rg(days[d]) / days[d][0]["o"] * 100 for d in DL[i - 20:i]) / 20
    f15 = [x for x in b if x["m"] < 570]
    if not f15 or avg <= 0:
        return 1
    o = b[0]["o"]
    if o < min(x["l"] for x in p):
        return 2
    return 2 if rg(f15) / o * 100 / avg > APLUS_F15 else 1


def gap_trade(b3, b15, r, H, live):
    """gap-down day: first 15m candle fully below PDL, later 15m close below its low -> PE at that close.
    SL = middle of first 15m candle, target 3R, else exit 15:12."""
    f = b15[0]
    k = b3[0]["o"] / 25000
    e = r["c"]; sl = (f["h"] + f["l"]) / 2; R = sl - e
    if R <= 5 * k or R > 150 * k:
        return None
    tg = e - GAP_RR * R
    out = None; xm = None; why = None
    for y in b3:
        if y["m"] < r["end"]:
            continue
        if y["h"] >= sl:
            out, xm, why = sl, y["m"] + 3, "SL"; break
        if y["l"] <= tg:
            out, xm, why = tg, y["m"] + 3, "TARGET"; break
        if y["m"] >= 912:
            out, xm, why = y["c"], y["m"] + 3, "EOD"; break
    is_open = False
    if out is None:
        y = b3[-1]; out, xm = y["c"], y["m"] + 3
        is_open = live; why = "OPEN" if live else "END"
    return dict(nm="gapPE", side=-1, pts=2 * (e - out), e=e, R=R, sl=sl, t2=tg, csl=sl, em=r["end"], xm=xm, why=why,
                be_m=None, lock_m=None, open=is_open, X=f["l"])


def run_day(days, DL, i, Q, live=False):
    """Trades of day DL[i]. live=True: a trade still running at the last bar is returned with open=True."""
    out = []
    if i < 21:
        return out
    D = DL[i]
    p = days[DL[i - 1]]
    H = max(r["h"] for r in p); L = min(r["l"] for r in p)
    b3 = days[D]
    if not b3:
        return out
    pc = p[-1]["c"]
    cl = [days[d][-1]["c"] for d in DL[i - Q.get("n", 20):i]]
    up = pc > sum(cl) / len(cl)
    b15 = agg(b3, 15)

    def rg_(d):
        b = days[d]
        return (max(x["h"] for x in b) - min(x["l"] for x in b)) / b[0]["o"] * 100
    atr5 = sum(rg_(d) for d in DL[i - 5:i]) / 5
    dop = b3[0]["o"]
    pb = agg(p, 15)
    busy = 0; cnt = 0
    Qg = Q.get
    LV = [v for v in range_levels(days, DL, i) if abs(v - H) > 15 and abs(v - L) > 15] if Qg("srRej") else []
    SETUPS = Qg("setups") or ALL_SETUPS
    lots = aplus_lots(days, DL, i)
    gap_day = Qg("gapPE") and len(b15) > 0 and b15[0]["h"] < L
    gap_done = False
    for j in range(len(b15)):
        r = b15[j]
        prev = b15[j - 1]["c"] if j > 0 else r["o"]
        if r["end"] > Q["last"]:
            break
        if r["end"] < busy:
            continue
        if (gap_day and not gap_done and j >= 1 and r["end"] <= GAP_LAST and b3[-1]["m"] + 3 >= r["end"]
                and r["c"] < b15[0]["l"] and prev >= b15[0]["l"]):
            gap_done = True
            gt = gap_trade(b3, b15, r, H, live)
            if gt:
                gt.update(D=D, up=up, lots=lots, k=None)
                out.append(gt)
                if gt["open"]:
                    return out
                busy = gt["xm"]
                continue
        if cnt >= Q["maxtr"]:
            continue
        hist = (pb + b15[:j])[-20:]
        avg = sum(abs(z["c"] - z["o"]) for z in hist) / min(20, len(pb) + j)

        def big(z):
            return z is not None and abs(z["c"] - z["o"]) > Q["bigM"] * avg
        sig = []
        if prev <= H and r["c"] > H:
            sig.append(["brkUp", 1, H, 0 if up else 1])
        if Qg("bncL") and not up and r["h"] >= L - (Qg("nearL") or Q["near"]) and r["c"] < L and prev < L and r["c"] < r["o"]:
            sig.append(["bncL", -1, L, 0])
        if not Qg("noBD") and prev >= L and r["c"] < L:
            sig.append(["brkDn", -1, L, 1 if up else 0])
        if (r["h"] >= H - Q["nearRej"] and r["c"] < H and prev < H and r["c"] < r["o"]
                and (j < 1 or r["h"] >= max(z["h"] for z in b15[max(0, j - Q["rise"]):j]))):
            sig.append(["rejH", -1, H, 0])
        if up and r["l"] <= H + Q["near"] and r["c"] > H and prev > H and r["c"] > r["o"]:
            sig.append(["bncH", 1, H, 0])
        f = b15[0]
        pavg = sum(abs(z["c"] - z["o"]) for z in pb[-20:]) / min(20, len(pb))
        if j >= 2 and abs(f["c"] - f["o"]) > Q["fcM"] * pavg and f["c"] < f["o"]:
            FL = f["l"]
            wu = r["h"] - max(r["o"], r["c"]); bd = abs(r["c"] - r["o"])
            if r["h"] >= FL - Q["fcNear"] and r["c"] < FL and prev < FL and (r["c"] < r["o"] or wu >= bd):
                sig.insert(0, ["rejFC", -1, FL, 0])
        if not sig and LV:
            ab = [v for v in LV if v > r["c"]]
            if ab:
                RL = min(ab)
                if (r["h"] >= RL - Q["nearRej"] and prev < RL and r["c"] < r["o"]
                        and (j < 1 or r["h"] >= max(z["h"] for z in b15[max(0, j - Q["rise"]):j]))):
                    sig.append(["srRej", -1, RL, 0])
        sig = [z for z in sig if z[0] in SETUPS]
        if not sig:
            continue
        if abs(r["c"] - r["o"]) < Q["minBody"] * avg and not sig[0][0].endswith("FC"):
            continue
        nm, side, X, needRT = sig[0]
        if Qg("vf") and up and nm in ("bncH", "rejH") and atr5 < 0.9:
            continue
        if Qg("mom2") and j >= 2 and (b15[j - 1]["c"] - b15[j - 1]["o"]) * side < 0 and (b15[j - 2]["c"] - b15[j - 2]["o"]) * side < 0:
            continue
        if Qg("chop") and not nm.endswith("FC"):
            cx = sum(1 for z in b15[:j] if z["h"] >= X and z["l"] <= X)
            if cx >= Q["chop"]:
                continue
        if not Q["retest"] and needRT:
            if side == 1:
                continue
            needRT = 0
        if not nm.endswith("FC") and (big(r) or big(b15[j - 1] if j > 0 else None)):
            continue
        touched = not needRT
        for qi, q in enumerate(b3):
            if not (q["m"] >= r["end"] and q["m"] < r["end"] + 3 * Q["W"]):
                continue
            pq = b3[qi - 1]
            rg = q["h"] - q["l"]
            if rg <= 0:
                continue
            if needRT:
                if (X - q["c"]) * side > 15:
                    break
                if (q["l"] <= X + Q["tol"]) if side == 1 else (q["h"] >= X - Q["tol"]):
                    touched = True
            if not touched:
                continue
            if side == 1:
                ok = q["c"] > q["o"] and q["c"] > pq["h"] and (q["c"] - q["o"]) >= Q["strong"] * rg
            else:
                ok = q["c"] < q["o"] and q["c"] < pq["l"] and (q["o"] - q["c"]) >= Q["strong"] * rg
            if not ok:
                continue
            z = [z for z in b15 if z["end"] <= q["m"] + 3][-1]
            e = q["c"]
            sl = z["l"] - Q["buf"] if side == 1 else z["h"] + Q["buf"]
            R = (e - sl) * side
            if R > Q["capR"]:
                s5 = b3[max(0, qi - 4):qi + 1]
                sl = min(y["l"] for y in s5) - 5 if side == 1 else max(y["h"] for y in s5) + 5
                R = (e - sl) * side
            if R < (Qg("minR") or 5) or R > Q["maxR"]:
                break
            if Qg("fo") and (e - dop) * side < Q["fo"]:
                break
            if Qg("room"):
                opp = L if side == -1 else H
                dist = (e - opp) * side * -1
                if dist > 0 and dist < Q["room"] * R:
                    break
            sx = Qg("sx") or 0
            t2 = e + side * 3 * R
            csl = sl; pts = None; xt = None; mx = 0.0; nn = 0
            why = None; be_m = None; lock_m = None
            for y in b3:
                if y["m"] <= q["m"]:
                    continue
                nn += 1
                if (y["l"] <= csl + sx) if side == 1 else (y["h"] >= csl - sx):
                    pts = 2 * (csl - e) * side; xt = y["m"]
                    why = "SL" if lock_m is None and be_m is None else ("LOCK" if lock_m is not None else "BE")
                    break
                mx = max(mx, y["h"] - e if side == 1 else e - y["l"])
                if Qg("be") and mx >= R:
                    csl = max(csl, e) if side == 1 else min(csl, e)
                    if be_m is None:
                        be_m = y["m"]
                if Qg("be") and mx >= 2 * R:
                    lv = e + side * R
                    csl = max(csl, lv) if side == 1 else min(csl, lv)
                    if lock_m is None:
                        lock_m = y["m"]
                if (y["h"] >= t2 + sx) if side == 1 else (y["l"] <= t2 - sx):
                    pts = 6 * R; xt = y["m"]; why = "TARGET"
                    break
                if Qg("ts") and nn >= 20 and mx < 0.5 * R:
                    pts = 2 * (y["c"] - e) * side; xt = y["m"]; why = "TIME"
                    break
                if y["m"] >= 912:
                    pts = 2 * (y["c"] - e) * side; xt = y["m"]; why = "EOD"
                    break
            is_open = False
            if pts is None:
                y = b3[-1]
                if live:
                    is_open = True
                pts = 2 * (y["c"] - e) * side; xt = y["m"]; why = "OPEN" if live else "END"
            out.append(dict(D=D, nm=nm, side=side, pts=pts, e=e, R=R, sl=sl, t2=t2, csl=csl, em=q["m"] + 3,
                            xm=xt + 3, why=why, be_m=None if be_m is None else be_m + 3,
                            lock_m=None if lock_m is None else lock_m + 3, open=is_open, up=up, X=X, lots=lots))
            if is_open:
                return out
            busy = xt + 3; cnt += 1
            break
    return out


def regime_on(days, DL, month):
    """adaptive rule: regime setups ON this month if they made > 0 pts (1 lot, after costs) in the
    previous 12 months (shadow run of all setups, no gap trade, no monthly stop)."""
    months = sorted({d[:7] for d in DL if d[:7] < month})
    months = [m for m in months if DL.index(next(d for d in DL if d.startswith(m))) >= 21]
    if len(months) < 12:
        return False
    tot = 0.0
    for m in months[-12:]:
        key = (id(days), m, len(DL))
        if key not in _SHADOW:
            k = month_k(days, DL, m); Q = params(k); Q["gapPE"] = 0; v = 0.0
            for i, D in enumerate(DL):
                if D.startswith(m):
                    for t in run_day(days, DL, i, Q):
                        if t["nm"] in REGIME_SETUPS:
                            v += (t["pts"] / k - 2 * COST_PTS) / 2
            _SHADOW[key] = v
        tot += _SHADOW[key]
    return tot > 0


_SHADOW = {}


def run_month(days, DL, month, upto=None, live=False, regime=None):
    """All trades of a month (monthly stop applied). upto: last day to include. Returns (trades, month_pts, stopped).
    regime: True/False (regime setups on/off); None = work it out from the last 12 months (needs ~13 months of days)."""
    k = month_k(days, DL, month)
    Q = params(k)
    if ADAPTIVE:
        if regime is None:
            regime = regime_on(days, DL, month)
        Q["setups"] = ALL_SETUPS if regime else CORE_SETUPS
    trades = []; c = 0.0; stopped = False
    for i, D in enumerate(DL):
        if not D.startswith(month) or (upto and D > upto):
            continue
        if stopped:
            break
        for t in run_day(days, DL, i, Q, live=live and D == DL[-1]):
            if stopped:
                break
            t["k"] = k
            trades.append(t)
            if t.get("open"):
                break
            c += (t["pts"] / k - 2 * COST_PTS) / 2
            if c <= MONTH_STOP:
                stopped = True
    return trades, c, stopped
