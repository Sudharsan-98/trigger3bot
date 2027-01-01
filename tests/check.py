# பழைய நாட்களை வெச்சு bot-ஐ test பண்ண. Angel, Telegram எதுவும் வேண்டாம்; code மாத்தினதும் முதல்ல இதை ஓட்டணும்.
#   python tests/check.py 2026-01-20                 அந்த நாள் என்ன message வந்திருக்கும்
#   python tests/check.py 2026-01-01 2026-12-11      அந்த காலத்துல மொத்த லாபம் / நஷ்டம், மாசம் வாரியா
# Option விலை இங்க ஒரு கணக்கு தான் (NIFTY 1 point = option 0.8 point, நிமிஷத்துக்கு 0.026 குறையும்); உண்மை விலை கொஞ்சம் மாறும்.
import collections, csv, datetime as dt, gzip, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "bot"))
import angel, main, rules, store, telegram, trades
import strategies as X
import tools as T

store.TOKEN = ""                                          # a test never touches today's state.json
raw = collections.defaultdict(dict)
with gzip.open(os.path.join(ROOT, "data", "nifty_one_minute.csv.gz"), "rt") as f:
    for r in list(csv.reader(f))[1:]:
        raw[r[0]][int(r[1])] = (int(r[1]), *map(float, r[2:6]))
BARS = {d: [v[m] for m in sorted(v)] for d, v in raw.items() if len(v) >= 300}; DAYS = sorted(BARS); B3 = {}
os.chdir(tempfile.mkdtemp())                              # never touch the real data folder
clk = {}; OUT = []; today = lambda: clk["t"].date().isoformat(); before = lambda n: [d for d in DAYS if d < today()][-n:]

def expiry(day):
    while day.weekday() != (3 if day < dt.date(2025, 9, 1) else 1):
        day += dt.timedelta(days=1)
    return day

def three(d):
    return B3.setdefault(d, [tuple(x) for x in X.agg(BARS[d], 3)])

def option_price(r):
    m = T.mins(clk["t"]) - 1; s = [x for x in BARS[today()] if x[0] <= m][-1][4]; k = int(r["token"])
    return round(max(5, (s - k if r["symbol"].endswith("CE") else k - s)) + 60 - 0.02 * (m - 555), 2)

T.now = lambda: clk["t"]
telegram.say = lambda text: OUT.append((T.clock12(T.mins(clk["t"])), text))
angel.load_options = lambda: []
angel.nearest_expiry = expiry
angel.find_option = lambda k, typ, exp: dict(symbol=f"{k}{typ}", token=str(k))
angel.option_price = option_price
angel.history_3m = lambda: {d: three(d) for d in before(420)}
angel.history_1m = lambda: {d: BARS[d] for d in before(45)}
angel.daily = lambda: [(d, BARS[d][0][1], max(x[2] for x in BARS[d]), min(x[3] for x in BARS[d]), BARS[d][-1][4]) for d in before(80)]
for mod in (angel, main, rules, trades):
    mod.log = lambda *a: None

def start(day):
    clk["t"] = dt.datetime.fromisoformat(day + "T09:12:03").replace(tzinfo=T.IST); trades.S.update(day=day, tr={}, rd={}, dec={})
    return main.Day(clk["t"].date())

def one_day(day):
    """minute by minute, exactly like the live bot"""
    D = start(day); OUT.clear()
    for m in range(556, 921):
        clk["t"] = clk["t"].replace(hour=m // 60, minute=m % 60); main.step(D, [x for x in BARS[day] if x[0] < m], m)
    telegram.say(trades.summary_text())
    return OUT

def period(a, z):
    """one look at the end of each day: fast"""
    month = collections.defaultdict(float); setup = collections.defaultdict(list); rules.month_so_far = lambda day: month[day[:7]]
    for day in [d for d in DAYS if a <= d <= z]:
        D = start(day); clk["t"] = clk["t"].replace(hour=15, minute=20); b = BARS[day]; tot = 0.0
        for x in rules.book(D.pdh_trades(b), b, 930, D.ctx):
            if not x["skip"] and not x.get("hold") and x["state"] == "closed":
                v = (.8 * x["pts"] - .026 * (x["t_out"] - x["t_in"])) * 65 - 300; tot += v; setup[main.C.NAMES[x["key"]]].append(v)
        month[day[:7]] += tot
    for k, v in sorted(setup.items(), key=lambda q: -sum(q[1])):
        print(f"{k:18} {len(v):4} trades  {sum(x > 0 for x in v) / len(v):4.0%} win  ₹{sum(v):>10,.0f}")
    print("\n" + "\n".join(f"{m}  ₹{v:>9,.0f}" for m, v in sorted(month.items())))
    print(f"\nமொத்தம் ₹{sum(month.values()):,.0f}, நஷ்ட மாசம் {sum(v < 0 for v in month.values())} / {len(month)}")

if __name__ == "__main__":
    if len(sys.argv) == 3:
        period(*sys.argv[1:])
    else:
        for t, text in one_day(sys.argv[1] if len(sys.argv) > 1 else DAYS[-1]):
            print(f"{t}  " + text.replace("\n", " | "))
