# Offline test: run bot_v2.live() for Dec 2026 days on local 1m data, with Angel candle calls failing
# randomly (rate-limit) and NIFTY LTP ticks served from the 1m data. Compare messages vs no failures.
import sys, csv, gzip, random, collections, datetime as dt, time as _t
sys.path.insert(0, "/home/claude/trigger3bot")
import pdh_bot as P, bot_v2 as B, v2_engine as V
M1 = collections.defaultdict(list)
for D, m, o, h, l, c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz', 'rt')))[1:]:
    M1[D].append((int(m), float(o), float(h), float(l), float(c)))
DL = sorted(d for d in M1 if len(M1[d]) >= 300)
clk = {}
def fnow(): return clk["t"]
def fsleep(s): clk["t"] += dt.timedelta(seconds=s)
def ftime(): return clk["t"].timestamp()
MSG = []
def ftg(m): MSG.append(f"{clk['t']:%d %H:%M} " + m.split("\n")[0][:90])
FAIL = {"p": 0}
def fbars(obj, token=None, tries=5, wait=None):
    if random.random() < FAIL["p"]:
        for k in range(tries): fsleep(wait or 5)
        raise RuntimeError("candle fetch failed: Access denied because of exceeding access rate")
    D = clk["t"].date().isoformat(); cut = P.mins(clk["t"] - dt.timedelta(seconds=3))
    return [dict(m=x[0], o=x[1], h=x[2], l=x[3], c=x[4]) for x in M1[D] if x[0] + 1 <= cut]
class Obj:
    def ltpData(self, ex, sym, tok):
        D = clk["t"].date().isoformat(); m = P.mins(clk["t"]); s = clk["t"].second
        bar = next((x for x in M1[D] if x[0] == m), None)
        if not bar: raise Exception("no")
        o, h, l, c = bar[1:]
        path = [o, h, l, c] if c >= o else [o, l, h, c]       # walk o->extreme->extreme->c through the minute
        px = path[min(3, s // 15)]
        return {"data": {"ltp": px}}
def agg3(b): return [dict(m=g[0], o=g[1], h=g[2], l=g[3], c=g[4]) for g in V.agg(b, 3)]
P.now = B.now = fnow; P.tg = B.tg = ftg; P.today_bars_1m = fbars
P.find_option = lambda *a, **k: None; P.opt_ltp = lambda *a: None; P.opt_price_at = lambda *a: None
P.mark_run = lambda: None
P.nearest_expiry = lambda ref=None, name="NIFTY": (lambda d: d + dt.timedelta(days=(1 - d.weekday()) % 7))(ref or clk["t"].date())
P.setup_days = lambda obj: {d: agg3(M1[d]) for d in DL[-60:] if d < clk["t"].date().isoformat()}
B.history_1m = lambda obj, cal_days=45: {d: M1[d] for d in DL[-60:] if d < clk["t"].date().isoformat()}
dly = {d: M1[d][-1][4] for d in DL}
B.daily_closes = lambda obj, cal_days=120: [(d, dly[d]) for d in DL if d < clk["t"].date().isoformat()][-90:]
B.save = lambda *a, **k: None
_t.sleep = fsleep; _t.time = ftime
B.SAMPLE = True
P.END_MIN, P.RESP_START = 920, 0
def run(p):
    FAIL["p"] = p; MSG.clear(); random.seed(1)
    for D in [d for d in DL if d >= "2026-12-01"]:
        B.TICKS.clear(); B.CACHE.clear()
        clk["t"] = dt.datetime.fromisoformat(D + "T09:05:00").replace(tzinfo=P.IST)
        B.live(Obj())
    return list(MSG)
a = run(0.0); b = run(0.35)
print("no failures:", len(a)); print("\n".join(a))
print("\n35% candle failures:", len(b))
for x, y in zip(a, b):
    if x != y: print("DIFF", x, "|", y)
if len(a) != len(b): print("count differs")
