# Offline replay of the live book() on 1-min history (no Angel): python tests/replay_v8e.py 2026-10-07 2026-12-11
import sys, gzip, csv, collections, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("TEST", "no")
import v2_engine as V, pdh_engine as E
import bot_v2 as B
M = collections.defaultdict(dict)
for r in list(csv.reader(gzip.open("data/nifty_one_minute.csv.gz", "rt")))[1:]:
    M[r[0]][int(r[1])] = (int(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]))
H1 = {d: [v[m] for m in sorted(v)] for d, v in M.items() if len(v) >= 300}
DL = sorted(H1)
def bars3(b): return [dict(m=g[0], o=g[1], h=g[2], l=g[3], c=g[4]) for g in V.agg(b, 3)]
H3 = {d: bars3(b) for d, b in H1.items()}
def day(D, month_rs=0.0):
    i = DL.index(D); prev = DL[:i]
    dly = {d: (max(x[2] for x in H1[d]), min(x[3] for x in H1[d]), H1[d][-1][4]) for d in prev[-45:]}
    e = None
    for d in prev[-45:]:
        e = V.ema_update(e, [z[4] for z in V.agg(H1[d], 15)])[-1]
    exp = (__import__("datetime").date.fromisoformat(D).weekday() == (3 if D < "2025-09-01" else 1))
    ctx = V.make_ctx(dly, D, e, exp)
    closes = [H1[d][-1][4] for d in prev[-80:]]
    reg = V.regime(closes[-60:]) if len(closes) >= 22 else "range"
    days = {d: H3[d] for d in prev[-420:]}; days[D] = H3[D]
    month = D[:7]
    trades, _, _ = E.run_month(days, sorted(days), month, upto=D, live=False, regime=E.regime_on({d: H3[d] for d in prev}, prev, month))
    pdh = [t for t in trades if t["D"] == D]
    B.month_rs = lambda d: month_rs
    return B.book(pdh, H1[D], 930, ctx, reg)
if __name__ == "__main__":
    a, z = sys.argv[1], sys.argv[2]; tot = 0; led = collections.defaultdict(float)
    for D in [d for d in DL if a <= d <= z]:
        its = day(D, led[D[:7]])
        for x in its:
            if x["skip"] or x.get("state") != "closed" and x.get("state") != "open":
                continue
            pts = x.get("pts", 0); mins = (x.get("t_out") or 929) - x["t_in"]
            rs = V.model_pnl(pts, mins, x["lots"]); tot += rs; led[D[:7]] += rs
            print(D, x["key"], "CE" if x["side"] > 0 else "PE", f"{x['t_in']//60}:{x['t_in']%60:02d}", x["lots"], x.get("why", "open"), f"{pts:+.0f}", round(rs))
    print("TOTAL Rs", round(tot))
