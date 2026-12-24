# NIFTY bot v2 (Setup Rules v7) -> Telegram. Does NOT place orders.
# 7 setups: PDH bot (pdh_engine.py) + 6 setups in v2_engine.py. Rules v8e+: one trade at a time, Day Stop, max 3/day, no entry after 14:00, monthly stop.
# Every cycle the whole day is rebuilt from Angel candles (restart safe), then only new events are sent.
import os, time, datetime as dt
import pdh_bot as P
import dash
import pdh_engine as E
import v2_engine as V

HEAD = {"pdh": "📘 PDH BOT", "fc": "🟥 FIRST 15m PE", "cl": "🟨 CLOSE LOCATION", "piv": "🟪 PIVOT RETEST PE",
        "mid": "🟦 MIDDAY BREAKOUT", "vwap": "🟩 VWAP RECLAIM CE", "exp": "🟧 EXPIRY MOMENTUM"}
WHY = {"TARGET": "Target hit 🎯", "SL": "SL hit ❌", "TRAIL": "Trailing SL hit 🔒", "TIME": "2 மணி நேரம் முடிஞ்சது",
       "EOD": "Day end", "12:00": "12:00 ஆகியும் +0.3R வரலை", "1h": "1 மணி நேரம் move இல்லை", "BE": "SL at entry (no loss)", "LOCK": "Locked profit 🔒"}
PDH_WHY = {"TARGET": "TARGET", "SL": "SL", "BE": "BE", "LOCK": "LOCK", "TIME": "1h", "EOD": "EOD"}
TRAIL_STEP = 25            # send a trailing-SL message only when the SL moved >= 25 NIFTY points
LOG = os.path.join("data", "v2_trades.csv")
log, tg, now, mins, hhmm = P.log, P.tg, P.now, P.mins, P.hhmm

# ---------------- data ----------------
def history_1m(obj, cal_days=45):
    """completed earlier sessions as {date: [(m,o,h,l,c)]} (full days only)"""
    end = now().replace(hour=15, minute=30, second=0, microsecond=0) - dt.timedelta(days=1)
    cur = end - dt.timedelta(days=cal_days); out = {}
    while cur < end:
        nxt = min(cur + dt.timedelta(days=20), end)
        rows = P.get_candles(obj, "NSE", P.NIFTY_TOKEN, "ONE_MINUTE", cur.replace(hour=9, minute=15), nxt.replace(hour=15, minute=30), tries=15)
        for ts, o, h, l, c, *_ in rows:
            ts = dt.datetime.fromisoformat(ts).astimezone(P.IST); m = mins(ts)
            if 555 <= m <= 929:
                out.setdefault(ts.date().isoformat(), {})[m] = (m, float(o), float(h), float(l), float(c))
        cur = nxt + dt.timedelta(days=1); time.sleep(1.5)
    return {d: [v[m] for m in sorted(v)] for d, v in out.items() if len(v) >= 300}

def daily_closes(obj, cal_days=120):
    end = now() - dt.timedelta(days=1)
    rows = P.get_candles(obj, "NSE", P.NIFTY_TOKEN, "ONE_DAY", (end - dt.timedelta(days=cal_days)).replace(hour=9, minute=15), end.replace(hour=15, minute=30), tries=10)
    return [(dt.datetime.fromisoformat(r[0]).astimezone(P.IST).date().isoformat(), float(r[4])) for r in rows]

# Angel's candle API sometimes answers "exceeding access rate" even at 1 call/min (known Angel issue).
# So: quick retries, and if candles still fail, build the missing 1-min candles from NIFTY LTP ticks.
SAMPLE = True          # LTP sampling between loops (off in demo)
DASH = True            # write dashboard status each minute (off in demo)
TICKS = {}             # minute -> [o, h, l, c] from NIFTY LTP
CACHE = []             # last good 1-min candles from Angel

def nifty_ltp(obj):
    try:
        return float(obj.ltpData("NSE", P.NIFTY_SYM, P.NIFTY_TOKEN)["data"]["ltp"])
    except Exception:
        return None

def add_tick(m, px):
    k = TICKS.get(m)
    if k is None:
        TICKS[m] = [px, px, px, px]
    else:
        k[1] = max(k[1], px); k[2] = min(k[2], px); k[3] = px

def wait_and_sample(obj, sec):
    """sleep `sec` seconds; in live mode sample NIFTY LTP every ~5 s meanwhile"""
    if not SAMPLE:
        time.sleep(sec); return
    end = time.time() + sec
    while True:
        left = end - time.time()
        if left <= 0:
            return
        px = nifty_ltp(obj)
        if px:
            add_tick(mins(now()), px)
        time.sleep(min(5, max(0.5, left)))

def today_1m(obj):
    global CACHE
    try:
        bars = [(x["m"], x["o"], x["h"], x["l"], x["c"]) for x in P.today_bars_1m(obj, tries=3, wait=2)]
        CACHE = bars
        return bars
    except RuntimeError as e:
        cut = mins(now() - dt.timedelta(seconds=3))
        last = CACHE[-1][0] if CACHE else 554
        extra = [(m, *TICKS[m]) for m in sorted(TICKS) if last < m and m + 1 <= cut and 555 <= m <= 929]
        if not CACHE and not extra:
            raise
        log(f"candles failed - LTP fallback: {len(CACHE)} Angel + {len(extra)} LTP candles")
        return CACHE + extra

def build_ctx(obj, today):
    h1 = history_1m(obj)
    h1.pop(today, None)
    dly = {d: (max(x[2] for x in b), min(x[3] for x in b), b[-1][4]) for d, b in h1.items()}
    e = None
    for d in sorted(h1):
        e = V.ema_update(e, [z[4] for z in V.agg(h1[d], 15)])[-1]
    exp = P.nearest_expiry(dt.date.fromisoformat(today))
    ctx = V.make_ctx(dly, today, e, exp is not None and exp.isoformat() == today)
    closes = [c for d, c in daily_closes(obj) if d < today]
    reg = V.regime(closes[-60:]) if len(closes) >= 22 else "range"
    log(f"v2 ctx: ATR {ctx['atr']:.0f} prev {ctx['prev']} expiry {ctx['expiry']} trend {reg}")
    return ctx, reg

# ---------------- decisions: a signal that was SKIP or BUY once stays that for the day ----------------
# Angel corrects its last candles a minute later (or the LTP fallback was used), so the rebuilt day can judge the same signal
# differently: 24 Dec it was SKIP 9:45, BUY 9:46, SKIP 9:48. dec = {signal id: {take, skip, silent, lots, it, o}}.
def decide(dec, it, upto, o=None):
    """remember the decision for this item (first one wins) and, for a BUY, how the trade looks now"""
    d = dec.setdefault(it["id"], dict(take=not it["skip"], skip=it["skip"], silent=it.get("silent"), lots=it.get("lots", 1)))
    if d["take"]:
        d.update(it=dict(it), seen=upto)
        if o is not None:
            d["o"] = o
    return d

def carry(d, b):
    """a trade that was entered but is no longer found in the corrected candles: follow it with its last known SL / target"""
    it = dict(d["it"]); s, ent = it["side"], it["entry"]
    if it["state"] == "closed":
        return it
    t = it.get("t_raw") or {}; sl = it["sl"] if it.get("csl") is None else it["csl"]
    if t.get("lock_m"):
        sl = ent + s * t["R"]
    elif t.get("be_m"):
        sl = ent
    end = min(it["t_in"] + 120, 900) if it["key"] == "mid" else 909 if it["key"] == "n3" else 912
    for m, o, h, l, c in b:
        if m < max(d["seen"], it["t_in"]):
            continue
        px, why = None, ""
        if (l <= sl) if s > 0 else (h >= sl):
            px, why = sl, "SL" if (ent - sl) * s > 0 else "BE" if sl == ent else "TRAIL"
        elif it.get("tg") and ((h >= it["tg"]) if s > 0 else (l <= it["tg"])):
            px, why = it["tg"], "TARGET"
        elif m >= end:
            px, why = c, "TIME" if it["key"] == "mid" else "EOD"
        if px is not None:
            it.update(state="closed", t_out=m, exit=px, why=why, pts=(px - ent) * s)
            if t:
                it["t_raw"] = dict(t, open=False, xm=m)
            return it
    it["state"] = "open"
    return it

# ---------------- the day's book ----------------
def book(pdh_trades, b, upto, ctx, reg, dec=None):
    """all of today's trades in time order with skips + v8e portfolio rules applied. dec: decisions already made today"""
    items = []
    for t in pdh_trades:
        it = dict(id=f"pdh{t['em']}", key="pdh", side=t["side"], t_in=t["em"], lots=t.get("lots", 1) or 1, t_raw=t,
                  entry=t["e"], sl=t["sl"], R=t["R"], tg=t["t2"],
                  skip=V.pdh_skip(b, t) or V.v7_skip(b, t["em"], t["side"], ctx["atr"], reg),
                  state="open" if t["open"] else "closed")
        if not t["open"]:
            it.update(t_out=t["xm"], why=PDH_WHY.get(t["why"], t["why"]), pts=t["pts"] / 2)
        items.append(it)
    sigs, raw = V.signals(b, upto, ctx, reg, [t["em"] for t in pdh_trades])
    last_px = b[-1][4] if b else None
    for s in sigs:
        r = V.simulate(b, s, last_px)
        if not r or r["state"] == "invalid":
            continue
        it = dict(id=s["key"], key=s["key"], side=s["side"], t_in=s["t"], lots=1, skip=s["skip"], silent=s.get("silent"),
                  exit_kind=s["exit"]["k"], **r)
        if r["state"] == "closed":
            it["pts"] = (r["exit"] - r["entry"]) * s["side"]
        items.append(it)
    dec = dec or {}; ids = {x["id"] for x in items}
    items += [carry(d, b) for i, d in dec.items() if d["take"] and i not in ids and d.get("it")]
    for it in items:
        if it["id"] in dec:
            d = dec[it["id"]]; it["skip"] = None if d["take"] else d["skip"]; it["silent"] = d["silent"]
    # ---- Rules v8e+ ----
    atr = ctx["atr"]
    for it in items:
        if it["skip"]:
            continue
        lim = V.sl_limit(it["key"], atr)                       # SL never wider than the v8e limit
        if abs(it["entry"] - it["sl"]) > lim:
            it["sl"] = it["entry"] - it["side"] * lim; it["R"] = lim
        ov = V.overlay(b, it, atr)                             # v8e exit rules on the 1-min path
        if ov:
            m, px, why = ov
            it.update(state="closed", t_out=m, exit=px, why=why, pts=(px - it["entry"]) * it["side"])
    items.sort(key=lambda x: x["t_in"]); taken = []
    held = [x for x in items if x["id"] in dec and not x["skip"]]                  # already entered: never judged again
    day = ctx["D"]; mrs = month_rs(day)
    for it in items:
        if it["skip"]:
            continue
        if it["id"] in dec:
            it["lots"] = dec[it["id"]]["lots"]; taken.append(it); continue
        if it["t_in"] >= V.LATE:
            it["skip"] = "14:00-க்கு மேல புது entry இல்ல"; it["silent"] = True; continue
        if len(taken) >= V.MAX_TRADES:
            it["skip"] = f"இன்று {V.MAX_TRADES} trade முடிஞ்சது"; it["silent"] = True; continue
        later = [x for x in held if x["t_in"] > it["t_in"]]                        # a signal that shows up late, behind an entered trade
        if later or not V.take_or_skip(it["t_in"], [(x["t_in"], x.get("t_out")) for x in taken]):
            it["skip"] = "ஏற்கனவே ஒரு trade open"; it["silent"] = True; continue
        closed = [x for x in taken if x.get("t_out") is not None and x["t_out"] <= it["t_in"]]
        losses = [x for x in closed if V.model_pnl(x.get("pts", 0), x["t_out"] - x["t_in"], x["lots"]) < 0]
        after = bool(losses)
        if after and not (it["key"] == "pdh" and len(losses) == 1):
            it["skip"] = "Day Stop - இன்று நஷ்டம் வந்துடுச்சு"; it["silent"] = True; continue
        stop = V.MONTH_STOP_PER_LOT * V.S4_LOTS
        if mrs + sum(V.model_pnl(x.get("pts", 0), x["t_out"] - x["t_in"], x["lots"]) for x in closed) <= -stop:
            it["skip"] = f"Monthly stop (−₹{stop:,})"; it["silent"] = True; continue
        it["lots"] = V.lots_for(it["key"], after)
        taken.append(it)
    return items

def month_rs(day):
    """realised Rs of the month before `day` from the trade log (rs_total, else the backtest model on nifty_points)"""
    tot = 0.0
    try:
        import csv
        for r in csv.DictReader(open(LOG, encoding="utf-8")):
            if r["date"] < day and r["date"][:7] == day[:7]:
                try:
                    tot += float(r["rs_total"])
                except Exception:
                    tot += V.model_pnl(float(r["nifty_points"]), 60, int(r.get("lots") or 1))
    except Exception:
        pass
    return tot

# ---------------- options + messages ----------------
def option_for(it, day):
    """v7: 1-strike ITM of the nearest expiry at least MIN_DTE calendar days away"""
    exp = P.nearest_expiry(day + dt.timedelta(days=V.MIN_DTE))
    dte = (exp - day).days if exp else 7
    depth = P.itm_depth(dte); atm = round(it["entry"] / 50) * 50
    k, typ = (atm - depth, "CE") if it["side"] > 0 else (atm + depth, "PE")
    bo = P.find_option(k, typ, exp) if exp else None
    return (bo, k, typ, P.delta_for(depth, dte))

def entry_msg(it, o, late):
    typ = "CE" if it["side"] > 0 else "PE"
    name = f"NIFTY {o['exp']:%d%b} {o['k']} {typ}".upper() if o.get("exp") else f"NIFTY {o['k']} {typ}"
    lines = [HEAD[it["key"]], ("⚠️ LATE - " if late else "") + f"✅ BUY {typ} NOW - {it['lots']} LOT", name]
    px = o.get("px"); d = o.get("d", 0.7); risk = abs(it["entry"] - it["sl"])
    trail = it["key"] in ("piv", "vwap")
    tgt_n = it.get("tg")
    if px:
        t_txt = "Trailing" if trail else (f"₹{px + d * abs(tgt_n - it['entry']):.0f}" if tgt_n else ("2 மணி நேரம்" if it["key"] == "mid" else "Day end"))
        lines += [f"Price: ₹{px:.0f}", f"SL: ₹{max(px - d * risk, 0):.0f}  |  Target: {t_txt}"]
    lines.append(f"(NIFTY {it['entry']:.0f} | SL {it['sl']:.0f}" + (f" | Target {tgt_n:.0f})" if tgt_n else ")"))
    return "\n".join(lines)

# follow-up messages (SL move / exit): short. Line 1 = which option + entry premium, line 2 = what to do,
# line 3 = setup name + date/time (user request 16 Dec: identify the position first, details last).
SHORT = {"pdh": "PDH", "fc": "First 15m", "cl": "Close Location", "piv": "Pivot", "mid": "Midday", "vwap": "VWAP", "exp": "Expiry"}
XWHY = {"NOGO": "⏱ 90 நிமிஷம் ஆகியும் move இல்ல", "TARGET": "🎯 Target", "SL": "❌ SL", "TRAIL": "🔒 Trailing SL", "BE": "Breakeven", "LOCK": "🔒 Profit lock",
        "TIME": "2 மணி நேரம் முடிஞ்சது", "EOD": "Day end", "12:00": "12:00 check (+0.3R வரலை)", "1h": "1 மணி நேரம் move இல்லை"}

def _opt_name(it, o):
    typ = "CE" if it["side"] > 0 else "PE"
    return f"NIFTY {o['exp']:%d%b} {o['k']} {typ}".upper() if o.get("exp") else f"NIFTY {o.get('k', '')} {typ}"

def _opt_line(it, o):
    name = _opt_name(it, o)
    return name + (f" | Entry {o['px']:.0f}" if o.get("px") else f" | NIFTY entry {it['entry']:.0f}")

def _foot(it):
    return f"{SHORT[it['key']]} · {now():%d %b %H:%M}"

def _sl_px(it, o, nifty_sl):
    d = o.get("d", 0.7)
    return f"{o['px'] + d * (nifty_sl - it['entry']) * it['side']:.0f}" if o.get("px") else f"NIFTY {nifty_sl:.0f}"

def sl_msg(it, o, new_sl, cur, kind="trailing"):
    return f"{_opt_line(it, o)}\n🔒 SL → {_sl_px(it, o, new_sl)} ({kind})\n{_foot(it)}"

def be_msg(it, o):
    lv = f"{o['px']:.0f}" if o.get("px") else f"NIFTY {it['entry']:.0f}"
    return f"{_opt_line(it, o)}\n🔒 SL → {lv} (breakeven)\n{_foot(it)}"

def lock_msg(it, o):
    t = it["t_raw"]
    return f"{_opt_line(it, o)}\n🔒 SL → {_sl_px(it, o, t['e'] + t['side'] * t['R'])} (profit lock)\n{_foot(it)}"

def exit_msg(it, o, cur):
    why = XWHY.get(it["why"], it["why"]); n = it["lots"]
    if cur and o.get("px"):
        pl = (cur - o["px"]) * P.LOT * n
        res = "₹0" if abs(pl) < 1 else f"{'+' if pl > 0 else '−'}₹{abs(pl):,.0f}" + (f" ({n} lot)" if n > 1 else "")
        l2 = f"⏹ EXIT {cur:.0f} {why} | {res}"
    else:
        l2 = f"⏹ EXIT {why} | NIFTY {it.get('pts', 0):+.0f} pts"
    return f"{_opt_line(it, o)}\n{l2}\n{_foot(it)}"

def skip_msg(it):
    typ = "CE" if it["side"] > 0 else "PE"
    return f"{HEAD[it['key']]}\n⏸ SKIP - {it['skip']}\n({typ} signal @ NIFTY {it['entry']:.0f})"

def save(it, o, cur, day):
    os.makedirs("data", exist_ok=True); new = not os.path.exists(LOG)
    rs = round((cur - o["px"]) * P.LOT * it["lots"]) if (cur and o.get("px")) else ""
    with open(LOG, "a", encoding="utf-8") as f:
        if new:
            f.write("date,setup,type,option,entry_time,nifty_entry,nifty_sl,exit_time,exit_reason,nifty_points,option_buy,option_sell,rs_total,lots\n")
        f.write(f"{day},{V.NAMES[it['key']]},{'CE' if it['side'] > 0 else 'PE'},{o['r']['symbol'] if o.get('r') else ''},{hhmm(it['t_in'])},"
                f"{it['entry']:.1f},{it['sl']:.1f},{hhmm(it.get('t_out', 0))},{it.get('why', '')},{it.get('pts', 0):+.1f},"
                f"{o.get('px') or ''},{cur or ''},{rs},{it['lots']}\n")

# ---------------- live ----------------
def live(obj):
    P.mark_run()
    today = now().date().isoformat(); day = now().date()
    hist = P.setup_days(obj); hist.pop(today, None)
    month = today[:7]; P.load_scrips()
    regime_pdh = E.regime_on(hist, sorted(hist), month)
    ctx, reg = build_ctx(obj, today)
    END = P.END_MIN; START = P.RESP_START
    if mins(now()) >= END:
        log("started after end time"); return
    if mins(now()) < 500:
        log("started before 8:20 - exit, the 9:05 run will handle today"); return
    if START == 0:
        tg(f"✅ Bot v2 ON ({now():%d %b}) - 7 setups, Rules v8e")
    sent = set(); opts = {}; trail_sent = {}; pdh_trades = []; last3 = None; done_sum = False
    dec = {}; synced = not START                       # p2: takes over the decisions of p1 (from the dashboard data) until 12:40
    while True:
        try:
            t_now = now(); m_now = mins(t_now)
            if m_now >= END:
                break
            if m_now < 556:
                time.sleep(30); continue
            b = today_1m(obj)
            if not b:
                if m_now >= 600:
                    log("no candles - holiday?")
                    if START == 0:
                        tg("Market leave - bot OFF")
                    return
                time.sleep(30); continue
            upto = b[-1][0] + 1
            # PDH engine on 3-min candles (only when a new 3-min candle closed)
            bars3 = [dict(m=g[0], o=g[1], h=g[2], l=g[3], c=g[4]) for g in V.agg(b, 3, upto)]
            if bars3 and bars3[-1]["m"] != last3:
                last3 = bars3[-1]["m"]
                days = dict(hist); days[today] = bars3
                trades, mpts, stopped = E.run_month(days, sorted(days), month, live=True, regime=regime_pdh)
                pdh_trades = [x for x in trades if x["D"] == today]
            if not synced and DASH:
                got = dash.decisions(today)
                if got:
                    dec = got; opts.update({i: d["o"] for i, d in got.items() if d.get("o")})
                synced = m_now >= START
            items = book(pdh_trades, b, upto, ctx, reg, dec)
            for it in items:
                iid = it["id"]
                if it["skip"]:
                    if it["state"] != "pending":
                        decide(dec, it, upto)
                    # send once, after the entry candle opened (state no longer "pending"), so the price is known
                    if ("s", iid) not in sent and it["state"] != "pending":
                        sent.add(("s", iid))
                        if not it.get("silent") and it["t_in"] >= START:
                            tg(skip_msg(it))
                    continue
                o = opts.setdefault(iid, {})
                if "k" not in o:
                    bo, k, typ, d = option_for(it, day)
                    o.update(k=k, d=d)
                    if bo:
                        o.update(r=bo[1], exp=bo[0])
                        o["px"] = P.opt_ltp(obj, bo[1]) if it["t_in"] >= m_now - 4 else (P.opt_price_at(obj, bo[1], it["t_in"] + 1) or P.opt_ltp(obj, bo[1]))
                decide(dec, it, upto, o)
                if ("e", iid) not in sent:
                    sent.add(("e", iid))
                    if it["t_in"] >= START:
                        tg(entry_msg(it, o, late=it["t_in"] < m_now - 5))
                if it["key"] == "pdh":
                    t = it["t_raw"]
                    for tag, mm, fn in (("b", t["be_m"], be_msg), ("l", t["lock_m"], lock_msg)):
                        if mm and (tag, iid) not in sent and (t["open"] or t["xm"] > mm):
                            sent.add((tag, iid))
                            if mm >= START:
                                tg(fn(it, o))
                elif it.get("moves"):
                    new_sl = it["moves"][-1][1]; last = trail_sent.get(iid, it["sl"])
                    if abs(new_sl - last) >= TRAIL_STEP and it["state"] == "open":
                        trail_sent[iid] = new_sl
                        if it["moves"][-1][0] >= START:
                            cur = P.opt_ltp(obj, o["r"]) if o.get("r") else None
                            tg(sl_msg(it, o, new_sl, cur))
                if it["state"] == "closed" and ("x", iid) not in sent:
                    sent.add(("x", iid))
                    if it["t_out"] >= START:
                        cur = P.opt_ltp(obj, o["r"]) if o.get("r") else None
                        o["out"] = cur
                        tg(exit_msg(it, o, cur))
                        try:
                            save(it, o, cur, today)
                        except Exception as e:
                            log("save error " + repr(e)[:200])
            if m_now >= 916 and not done_sum and END >= 920:
                done_sum = True
                taken = [x for x in items if not x["skip"] and x["state"] == "closed"]
                lines = [f"📊 இன்று: {len(taken)} trades"]; tot = 0; n_rs = 0
                for x in taken:
                    o = opts.get(x["id"], {}); ic = HEAD[x["key"]].split(" ", 1)[0]
                    if o.get("px") and o.get("out"):
                        rs = (o["out"] - o["px"]) * P.LOT * x["lots"]; tot += rs; n_rs += 1
                        lines.append(f"{ic} {V.NAMES[x['key']]} {'+' if rs >= 0 else '-'}₹{abs(rs):,.0f}")
                    else:          # no option price: estimate Rs with the backtest model
                        rs = V.model_pnl(x.get("pts", 0), (x.get("t_out") or x["t_in"]) - x["t_in"], x["lots"]); tot += rs; n_rs += 1
                        lines.append(f"{ic} {V.NAMES[x['key']]} ≈{'+' if rs >= 0 else '-'}₹{abs(rs):,.0f}")
                if n_rs:
                    lines.append(f"மொத்தம்: {'+' if tot >= 0 else '-'}₹{abs(tot):,.0f}")
                tg("\n".join(lines))
            if DASH and synced:                        # before 12:40 the page still belongs to p1
                try:
                    dash.push(dict(dash.build(now(), b, items, opts, ctx, reg, P.LOT, _opt_name), dec=dec))
                except Exception as e:
                    log("dash error " + repr(e)[:150])
            log(f"v2 {hhmm(upto)} | items " + ", ".join(f"{x['key']}:{x['state']}{'(skip)' if x['skip'] else ''}" for x in items))
        except Exception as e:
            msg = repr(e).lower(); log("ERROR " + repr(e)[:300])
            if any(w in msg for w in ("token", "session", "invalid", "unauthor")):
                try:
                    obj = P.angel_login()
                except Exception as e2:
                    log("relogin failed " + repr(e2)[:200])
        t = now(); wait_and_sample(obj, max(5, 60 - t.second + 3))   # once a minute, just after the 1-min candle closes
    if END >= 920:
        tg("Bot v2 OFF")

# ---------------- demo: this month's days replayed through live() with a fake clock ----------------
def demo(obj):
    """TEST: every trading day of the demo months (env DEMO_MONTHS="2026-11,2026-12"; default last month + this month)
    is run through the real live() loop on Angel's 1-min history, with option prices from that day.
    Same messages as live, each prefixed with date + time (real trade illa)."""
    import types
    first = now().replace(day=1) - dt.timedelta(days=1)
    months = [m.strip() for m in (os.environ.get("DEMO_MONTHS") or f"{first:%Y-%m},{now():%Y-%m}").split(",") if m.strip()]
    h1_all = history_1m(obj, 110)
    hist3_all = P.setup_days(obj)
    closes_all = daily_closes(obj, 200)
    month = " + ".join(months)
    days = [d for d in sorted(h1_all) if d[:7] in months]
    real_tg, real_now, real_sleep = P.tg, P.now, time.sleep
    clk = {}
    def fnow(): return clk["t"]
    def fsleep(sec): clk["t"] += dt.timedelta(seconds=sec)
    def ftg(msg):
        if msg.startswith("✅ Bot v2 ON") or msg.startswith("Bot v2 OFF"):
            return
        real_tg(msg if msg.startswith("NIFTY ") else f"📅 {clk['t']:%d %b %H:%M}\n" + msg); real_sleep(1.2)
    def fbars(obj_, token=None, **k):
        D = clk["t"].date().isoformat(); cut = mins(clk["t"])
        return [dict(m=x[0], o=x[1], h=x[2], l=x[3], c=x[4]) for x in h1_all[D] if x[0] + 1 <= cut]
    def fltp(obj_, r):
        return P.opt_price_on(obj_, r, clk["t"].date().isoformat(), mins(clk["t"]))
    def fat(obj_, r, m):
        return P.opt_price_on(obj_, r, clk["t"].date().isoformat(), m)
    tdays = set(h1_all)
    def fexp(ref=None, name="NIFTY"):          # weekly expiry by rule (scrip master has no expired contracts)
        d = ref or clk["t"].date()
        while d.weekday() != 1:
            d += dt.timedelta(days=1)
        x = d
        while x.isoformat() <= max(tdays) and x.isoformat() not in tdays and x > d - dt.timedelta(days=4) and x > (ref or d):
            x -= dt.timedelta(days=1)
        return x
    patches = dict(now=fnow, tg=ftg, today_bars_1m=fbars, opt_ltp=fltp, opt_price_at=fat, mark_run=lambda: None,
                   nearest_expiry=fexp, setup_days=lambda obj_: {d: b for d, b in hist3_all.items() if d < clk["t"].date().isoformat()})
    saved = {k: getattr(P, k) for k in patches}
    g = globals(); saved_g = {k: g[k] for k in ("now", "tg", "history_1m", "daily_closes", "save")}
    real_tg(f"🧪 TEST - bot v2 (Rules v8e), {month} ({len(days)} naal), live messages maadhiri (real trade illa)")
    try:
        for k, v in patches.items():
            setattr(P, k, v)
        g["now"], g["tg"] = fnow, ftg
        g["SAMPLE"] = False
        g["DASH"] = False
        g["save"] = lambda *a, **k: None          # demo trades never go into the real trade log
        g["history_1m"] = lambda obj_, cal_days=45: {d: b for d, b in h1_all.items() if d < clk["t"].date().isoformat()}
        g["daily_closes"] = lambda obj_, cal_days=120: [x for x in closes_all if x[0] < clk["t"].date().isoformat()]
        time.sleep = fsleep
        P.END_MIN, P.RESP_START = 920, 0
        for D in days:
            clk["t"] = dt.datetime.fromisoformat(D + "T09:05:00").replace(tzinfo=P.IST)
            try:
                live(obj)
            except Exception as e:
                real_tg(f"🧪 {D} error: {repr(e)[:150]}")
    finally:
        time.sleep = real_sleep
        for k, v in saved.items():
            setattr(P, k, v)
        g.update(saved_g)
    real_tg("🧪 TEST mudinjathu")

def main():
    obj = P.angel_login()
    log(f"Angel login OK, v2 mode {P.MODE}")
    if P.MODE == "demo":
        demo(obj)
    else:
        live(obj)

if __name__ == "__main__":
    main()
