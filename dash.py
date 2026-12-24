# Live dashboard data: bot_v2 calls update() once a minute; it writes status.json to the "dash-data" branch
# through the GitHub API (GITHUB_TOKEN of the Actions run). docs/index.html (GitHub Pages) reads it.
import os, json, base64, datetime as dt
import requests

REPO = os.environ.get("GITHUB_REPOSITORY", "Sudharsan-98/trigger3bot")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
BRANCH = "dash-data"
PATH = "status.json"
API = f"https://api.github.com/repos/{REPO}/contents/{PATH}"
_sha = {"v": None}

NAMES = {"pdh": "PDH bot", "fc": "First 15m PE", "cl": "Close Location", "piv": "Pivot Retest PE",
         "mid": "Midday Breakout", "vwap": "VWAP Reclaim CE", "exp": "Expiry Momentum"}
ICON = {"pdh": "📘", "fc": "🟥", "cl": "🟨", "piv": "🟪", "mid": "🟦", "vwap": "🟩", "exp": "🟧"}
WIN = {"pdh": (570, 870), "fc": (570, 660), "cl": (585, 645), "piv": (585, 780), "mid": (735, 840), "vwap": (660, 870), "exp": (780, 780)}

def hm(m):
    return f"{m // 60}:{m % 60:02d}"

def levels(prev):
    H, L, C = prev
    P = (H + L + C) / 3
    return dict(pdh=H, pdl=L, pdc=C, pivot=P, r1=2 * P - L, r2=P + (H - L), r3=H + 2 * (P - L),
                s1=2 * P - H, s2=P - (H - L), s3=L - 2 * (H - P))

def build(t_now, b, items, opts, ctx, reg, lot, name_of):
    m = t_now.hour * 60 + t_now.minute
    last = b[-1][4] if b else None
    o0 = b[0][1] if b else None
    pc = ctx["prev"][2]
    hi = max(x[2] for x in b) if b else None
    lo = min(x[3] for x in b) if b else None
    tp = [(x[2] + x[3] + x[4]) / 3 for x in b]
    vwap = sum(tp) / len(tp) if tp else None
    l60 = b[-60:]
    quiet = bool(l60) and (max(x[2] for x in l60) - min(x[3] for x in l60)) < 0.15 * ctx["atr"]
    pos = (pc - ctx["prev"][1]) / max(ctx["prev"][0] - ctx["prev"][1], 1)

    open_t, closed_t, day_rs, has_rs = [], [], 0.0, False
    by_key = {}
    for it in items:
        by_key.setdefault(it["key"], []).append(it)
        if it["skip"]:
            continue
        o = opts.get(it["id"], {})
        row = dict(setup=NAMES[it["key"]], icon=ICON[it["key"]], side="CE" if it["side"] > 0 else "PE",
                   option=name_of(it, o), lots=it["lots"], t_in=hm(it["t_in"]),
                   nifty_entry=round(it["entry"], 1), nifty_sl=round(it.get("csl", it["sl"]) or it["sl"], 1))
        d = o.get("d", 0.7)
        if o.get("px"):
            row["entry"] = round(o["px"], 1)
            row["sl"] = round(o["px"] + d * (row["nifty_sl"] - it["entry"]) * it["side"], 1)
        if it["state"] == "open":
            if o.get("px") and last:
                now_px = o["px"] + d * (last - it["entry"]) * it["side"]
                row["now"] = round(now_px, 1); row["rs"] = round((now_px - o["px"]) * lot * it["lots"])
                day_rs += row["rs"]; has_rs = True
            row["nifty_pts"] = round((last - it["entry"]) * it["side"], 1) if last else None
            open_t.append(row)
        elif it["state"] == "closed":
            row["t_out"] = hm(it.get("t_out", 0)); row["why"] = it.get("why", "")
            row["nifty_pts"] = round(it.get("pts", 0), 1)
            if o.get("px") and o.get("out"):
                row["exit"] = round(o["out"], 1); row["rs"] = round((o["out"] - o["px"]) * lot * it["lots"])
                day_rs += row["rs"]; has_rs = True
            closed_t.append(row)

    setups = []
    for k in ("pdh", "fc", "cl", "piv", "mid", "vwap", "exp"):
        a, z = WIN[k]; st, txt = "wait", "காத்திருக்கு"
        its = by_key.get(k, [])
        if its:
            it = its[-1]
            if it["skip"]:
                st, txt = "skip", "Skip: " + str(it["skip"])
            elif it["state"] == "open":
                st, txt = "open", "Trade open"
            elif it["state"] == "closed":
                st, txt = "done", f"முடிஞ்சது ({it.get('pts', 0):+.0f} pts)"
            else:
                st, txt = "open", "Entry வருது"
        elif k == "exp" and not ctx.get("expiry"):
            st, txt = "na", "இன்னைக்கு expiry இல்லை"
        elif k == "cl" and 0.15 < pos < 0.85:
            st, txt = "na", "இன்னைக்கு இல்லை (நேத்து close நடுவுல)"
        elif m < a:
            st, txt = "later", f"{hm(a)} முதல்"
        elif m > z:
            st, txt = "na", "நேரம் முடிஞ்சது"
        setups.append(dict(key=k, icon=ICON[k], name=NAMES[k], state=st, text=txt, window=hm(a) if a == z else f"{hm(a)}–{hm(z)}"))

    nxt = [s for s in setups if s["state"] in ("later", "wait")]
    if open_t:
        status, msg = "open", f"{len(open_t)} trade open"
    elif m >= 912:
        status, msg = "done", "இன்னைக்கு முடிஞ்சது"
    elif quiet:
        status, msg = "quiet", "Market அமைதி - trade வேண்டாம்"
    elif not nxt:
        status, msg = "done", "இன்னைக்கு இனி setup இல்லை"
    else:
        status, msg = "wait", "காத்திருங்க - இப்போ entry இல்லை"
    lat = [s for s in setups if s["state"] == "later"]
    nx = min(lat, key=lambda s: WIN[s["key"]][0]) if lat else None

    return dict(
        updated=t_now.strftime("%Y-%m-%d %H:%M"), date=t_now.strftime("%d %b %Y"),
        status=status, message=msg, next=(f"{nx['window'].split('–')[0]} {nx['name']}" if nx else ""),
        nifty=dict(last=last, chg=round(last - pc, 2) if last else None, chg_pct=round((last - pc) / pc * 100, 2) if last else None,
                   open=o0, high=hi, low=lo, vwap=round(vwap, 1) if vwap else None),
        info=dict(trend=reg, atr=round(ctx["atr"]), expiry=bool(ctx.get("expiry"))),
        levels={k: round(v, 1) for k, v in levels(ctx["prev"]).items()},
        setups=setups, open=open_t, closed=closed_t,
        day_rs=round(day_rs) if has_rs else None)

def fix_dec(dec):
    """decisions read back from JSON: the expiry is a date again"""
    for d in dec.values():
        for o in (d.get("o"),):
            if o and isinstance(o.get("exp"), str):
                o["exp"] = dt.date.fromisoformat(o["exp"][:10])
    return dec

def decisions(day):
    """the BUY / SKIP decisions of the job before this one (p1 -> p2 at 12:35), {} if there are none for `day`"""
    if not TOKEN:
        return {}
    try:
        r = requests.get(API, headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github.raw+json"}, params={"ref": BRANCH}, timeout=10)
        x = r.json() if r.status_code == 200 else {}
        return fix_dec(x.get("dec") or {}) if x.get("updated", "")[:10] == day else {}
    except Exception:
        return {}

def push(data):
    if not TOKEN:
        return
    h = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}
    body = base64.b64encode(json.dumps(data, ensure_ascii=False, default=str).encode()).decode()
    for _ in range(2):
        if _sha["v"] is None:
            r = requests.get(API, headers=h, params={"ref": BRANCH}, timeout=10)
            _sha["v"] = r.json().get("sha") if r.status_code == 200 else ""
        p = {"message": "dash", "content": body, "branch": BRANCH}
        if _sha["v"]:
            p["sha"] = _sha["v"]
        r = requests.put(API, headers=h, json=p, timeout=10)
        if r.status_code in (200, 201):
            _sha["v"] = r.json()["content"]["sha"]; return
        _sha["v"] = None          # someone else wrote (p1/p2 overlap) -> re-read sha and retry once
