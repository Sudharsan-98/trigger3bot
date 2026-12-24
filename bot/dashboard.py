# Dashboard page-க்கு data: "ரெடியா இருங்க" / ENTRY / SKIP / WAIT, open trades. Page: docs/index.html
# "ரெடி" எப்படி: அடுத்த 15 நிமிஷம் NIFTY மேல / கீழ / அப்படியே போனா என்ன ஆகும்னு அதே strategy code-ல போட்டு பார்க்குது.
import os, json, base64
import requests
import settings as C
import strategies as X
import rules
import tools as T
from tools import log, clock12
from trades import S, base, option_name, pick_option, price, save_state

KEYS = ("pdh", "fc", "cl", "piv", "mid", "vwap", "exp", "morn", "quiet", "uturn", "gapc", "burst", "n3")
REACH, HORIZON = 20, 15                                   # NIFTY points, minutes looked ahead
GONE = 3                                                  # minutes without a chance -> SKIP
TOKEN = os.environ.get("GITHUB_TOKEN", "")
URL = f"https://api.github.com/repos/{os.environ.get('GITHUB_REPOSITORY', 'Sudharsan-98/trigger3bot')}/contents/dash.json"
sha = [None]

def paths(x):
    """[(points at minute 5, points at minute 10-15)] sorted by how far NIFTY has to move"""
    p = [(0, 0), (x / 2, x / 2), (-x / 2, -x / 2), (x, x), (-x, -x), (x / 2, 0), (-x / 2, 0), (x / 2, -x / 2), (-x / 2, x / 2),
         (x, x / 2), (-x, -x / 2), (x, 0), (-x, 0), (x, -x / 2), (-x, x / 2)]
    return sorted(p, key=lambda q: abs(q[0]) + abs(q[1] - q[0]))

def extend(b, a, z):
    """today's candles + 15 possible next minutes"""
    out = list(b); m, c = b[-1][0], b[-1][4]; o = c
    for i in range(1, HORIZON + 1):
        q = c + (a * i / 5 if i <= 5 else a + (z - a) * (i - 5) / 5 if i <= 10 else z)
        out.append((m + i, o, max(o, q), min(o, q), q)); o = q
    return out

def coming(b, ctx, pdh_of, known):
    """{(key, side): trade} that could come in the next 15 minutes"""
    upto = b[-1][0] + 1; got = {}
    if upto < C.LAST_ENTRY:
        for a, z in paths(REACH):
            b2 = extend(b, a, z)
            for it in rules.book(pdh_of(b2), b2, b2[-1][0] + 1, ctx):
                if not it["skip"] and it["t_in"] >= upto and it["id"] not in known:
                    got.setdefault((base(it["key"]), it["side"]), it)
    return got

def watch(b, ctx, day, pdh_of):
    """one minute of the READY board; returns all signals of today"""
    upto = b[-1][0] + 1; rd = S["rd"]; items = rules.book(pdh_of(b), b, upto, ctx, S["dec"])
    for (key, side), it in coming(b, ctx, pdh_of, {x["id"] for x in items if not x["skip"]}).items():
        k = f"{key}{side}"; r = rd.get(k)
        if not r or r["st"] != "ready":
            r = rd[k] = dict(key=key, side=side, st="ready", since=upto, at=0, o={})
        r["last"] = upto; r["lvl"] = round(it["entry"])
        if abs(r["at"] - it["entry"]) > 60 or not r["o"].get("px"):
            r["o"] = pick_option(it, day); r["at"] = it["entry"]
        else:
            r["o"]["px"] = price(r["o"]) or r["o"]["px"]
    for it in items:
        k = f"{base(it['key'])}{it['side']}"
        if it["skip"] or it["t_in"] < upto - 1:
            continue
        r = rd.get(k)
        if r and r["st"] == "ready":
            r.update(st="entry", when=upto)
            if r["o"].get("r"): r["o"]["px"] = price(r["o"]) or r["o"].get("px")
        elif not r or r["st"] == "skip" or upto - r["when"] > 1:      # came without a warning (a sudden candle)
            t = S["tr"].get(it["id"])
            rd[k] = dict(key=base(it["key"]), side=it["side"], st="entry", since=upto, when=upto, at=it["entry"], lvl=round(it["entry"]), o=dict(t["o"]) if t else pick_option(it, day))
    for r in rd.values():
        if r["st"] == "ready" and upto - r["last"] >= GONE:
            r.update(st="skip", when=upto)
    return items

def board(b, ctx, items):
    """the JSON the page shows"""
    t = T.now(); upto = b[-1][0] + 1; last = b[-1][4]; pc = ctx["prev"][2]; rd = S["rd"]; alerts, setups, op, cl, day = [], [], [], [], None
    for r in rd.values():
        ago = upto - r.get("when", upto)
        if r["st"] == "ready" or r["st"] == "skip" and ago < 10 or r["st"] == "entry" and ago < 5:
            alerts.append(dict(st=r["st"], name=C.NAMES[r["key"]], opt=option_name(r, r["o"]) if r["o"].get("k") else "",
                               px=round(r["o"]["px"]) if r["o"].get("px") else None, side="CE" if r["side"] > 0 else "PE", lvl=r["lvl"], since=clock12(r["since"])))
    alerts.sort(key=lambda x: (("entry", "ready", "skip").index(x["st"]), abs(x["lvl"] - last)))
    took = [x for x in items if not x["skip"]]; came = {x["key"] for x in items}
    loss = sum(x["state"] == "closed" and rules.money(x.get("pts", 0), x["t_out"] - x["t_in"]) < 0 for x in took)
    # only the first of Pivot Retest / Midday per day counts, and VWAP Reclaim only when nothing came before it (skipped signals count too)
    blocked = ({"piv", "mid", "vwap"} if came & {"piv", "mid"} else {"vwap"} if came & {"fc", "cl", "pdh"} else set()) | (came & {"fc", "cl", "exp"})
    for key in KEYS:
        a, z = X.WINDOW[key]; z = min(z, C.LAST_ENTRY); mine = [x for x in took if base(x["key"]) == key]
        mr = [r for r in rd.values() if r["key"] == key]; sk = [r for r in mr if r["st"] == "skip"]
        if any(r["st"] == "ready" for r in mr): st, tx = "ready", "ரெடியா இருங்க"
        elif mine and mine[-1]["state"] != "closed": st, tx = "open", "ENTRY"
        elif mine: st, tx = "done", "முடிஞ்சது"
        elif upto > z or not X.possible(key, b, ctx) or key in blocked or len(took) >= C.MAX_TRADES or loss > 1 or loss == 1 and key not in C.SECOND_CHANCE:
            st, tx = ("skip", "SKIP") if sk else ("na", "இன்னைக்கு வராது")
        elif sk and upto - max(r["when"] for r in sk) < 30: st, tx = "skip", "SKIP"
        else: st, tx = "wait", "WAIT" if upto >= a else f"WAIT ({clock12(a)} முதல்)"
        setups.append(dict(name=C.NAMES[key], state=st, text=tx))
    for x in S["tr"].values():
        o = x["o"]
        if not o.get("px"):
            continue
        row = dict(setup=C.NAMES[x["key"]], option=option_name(x, o), side="CE" if x["side"] > 0 else "PE", t_in=clock12(x["t_in"]), entry=round(o["px"]))
        if x["closed"]:
            if x.get("out"):
                row.update(exit=round(x["out"]), rs=round((x["out"] - o["px"]) * C.LOT - C.COST)); day = (day or 0) + row["rs"]
            cl.append(row)
        else:
            px = price(o); row.update(sl=round(x.get("sl_now") or x["sl_px"]), now=round(px) if px else None, rs=round((px - o["px"]) * C.LOT - C.COST) if px else None); op.append(row)
    return dict(updated=t.strftime("%Y-%m-%d %H:%M"), date=t.strftime("%d %b %Y"), nifty=dict(last=last, chg=round(last - pc, 1), pct=round((last - pc) / pc * 100, 2)),
                over=upto >= C.LAST_ENTRY, alerts=alerts, setups=setups, open=op, closed=cl, day=day)

def push(data):
    """dash.json on the branch dash-new; the page reads it from there"""
    h = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}
    p = dict(message="dash", branch="dash-new", content=base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode())
    for _ in range(2):
        if sha[0] is None:
            r = requests.get(URL, headers=h, params={"ref": "dash-new"}, timeout=10); sha[0] = r.json().get("sha") if r.status_code == 200 else ""
        r = requests.put(URL, headers=h, json=dict(p, **({"sha": sha[0]} if sha[0] else {})), timeout=10)
        if r.status_code in (200, 201):
            sha[0] = r.json()["content"]["sha"]; return
        sha[0] = None
    log(f"dashboard push: {r.status_code}")

def update(b, ctx, day, pdh_of):
    """never in the way of the messages: any problem here is only logged"""
    try:
        items = watch(b, ctx, day, pdh_of); save_state()
        if TOKEN:
            push(board(b, ctx, items))
    except Exception as e:
        log("dashboard " + repr(e)[:200])
