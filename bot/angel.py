# Angel One: login, NIFTY candles, option விலை. (Order எதுவும் போடாது)
import os, time, datetime as dt
import requests, pyotp
import settings as C
import tools as T
from tools import log, mins

NIFTY = "99926000"
SCRIP_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
api = {"obj": None}             # the logged-in session
scrips = []                     # list of NIFTY option contracts

# ---------------- login ----------------
def login():
    from SmartApi import SmartConnect
    key, client, pin, totp = (os.environ.get(k, "").strip() for k in ("API_KEY", "CLIENT_ID", "PIN", "TOTP_SECRET"))
    last = None
    for k in range(8):
        try:
            obj = SmartConnect(api_key=key); d = obj.generateSession(client, pin, pyotp.TOTP(totp).now())
            if d and d.get("status"):
                api["obj"] = obj; return
            last = d
        except Exception as e:
            last = repr(e)[:200]
        log(f"login retry {k + 1}: {last}"); time.sleep(20)
    raise RuntimeError(f"Angel login failed: {last}")

# ---------------- candles ----------------
def candles(token, interval, start, end, tries=5, wait=None, exch="NSE"):
    p = {"exchange": exch, "symboltoken": token, "interval": interval, "fromdate": f"{start:%Y-%m-%d %H:%M}", "todate": f"{end:%Y-%m-%d %H:%M}"}
    last = None
    for k in range(tries):
        try:
            r = api["obj"].getCandleData(p)
            if r and r.get("status"):
                return r.get("data") or []
            last = r
        except Exception as e:
            last = repr(e)[:200]
        log(f"candle retry {k + 1}: {last}"); time.sleep(wait if wait is not None else min(60, 5 + 5 * k))
    raise RuntimeError(f"candle fetch failed: {last}")

def by_day(rows):
    """{date: [(minute, open, high, low, close)]}"""
    out = {}
    for ts, o, h, l, c, *_ in rows:
        ts = dt.datetime.fromisoformat(ts).astimezone(T.IST); m = mins(ts)
        if 555 <= m <= 929:
            out.setdefault(ts.date().isoformat(), {})[m] = (m, float(o), float(h), float(l), float(c))
    return {d: [v[m] for m in sorted(v)] for d, v in out.items()}

def history(interval, days, step, full):
    """earlier full sessions, loaded in pieces of `step` days"""
    end = T.now().replace(hour=15, minute=30, second=0, microsecond=0) - dt.timedelta(days=1); cur = end - dt.timedelta(days=days); rows = []
    while cur < end:
        nxt = min(cur + dt.timedelta(days=step), end)
        rows += candles(NIFTY, interval, cur.replace(hour=9, minute=15), nxt.replace(hour=15, minute=30), tries=15)
        cur = nxt + dt.timedelta(days=1); time.sleep(1.5)
    return {d: b for d, b in by_day(rows).items() if len(b) >= full}

def history_3m():
    """13 months of 3-min candles (PDH bot)"""
    h = history("THREE_MINUTE", 420, 25, 100)
    if len(h) < 25:
        raise RuntimeError(f"history too short: {len(h)} days")
    return h

def history_1m():
    """45 days of 1-min candles (all other strategies)"""
    return history("ONE_MINUTE", 45, 20, 300)

def daily():
    """[(date, open, high, low, close)] of earlier days"""
    end = T.now(); today = end.date().isoformat()
    rows = candles(NIFTY, "ONE_DAY", (end - dt.timedelta(days=120)).replace(hour=9, minute=15), end, tries=10)
    out = [(dt.datetime.fromisoformat(r[0]).astimezone(T.IST).date().isoformat(), *map(float, r[1:5])) for r in rows]
    return [r for r in out if r[0] < today]

def fetch_today(tries=3, wait=2):
    """today's finished 1-min candles"""
    t = T.now(); rows = candles(NIFTY, "ONE_MINUTE", t.replace(hour=9, minute=15), t, tries=tries, wait=wait)
    cut = mins(t - dt.timedelta(seconds=3))
    return [x for x in by_day(rows).get(t.date().isoformat(), []) if x[0] + 1 <= cut]

# Angel சில நேரம் candle தராது. அப்போ NIFTY live விலைல இருந்து candle செய்றோம்.
ticks, cache = {}, []

def nifty_price():
    try:
        return float(api["obj"].ltpData("NSE", "Nifty 50", NIFTY)["data"]["ltp"])
    except Exception:
        return None

def wait(sec):
    """wait `sec` seconds and note the NIFTY price every 5 seconds"""
    end = time.time() + sec
    while end - time.time() > 0:
        px = nifty_price()
        if px:
            k = ticks.setdefault(mins(T.now()), [px] * 4); k[1] = max(k[1], px); k[2] = min(k[2], px); k[3] = px
        time.sleep(min(5, max(0.5, end - time.time())))

def today():
    """today's 1-min candles up to now; short retries when the last one is not there yet"""
    b = []
    for _ in range(3):
        try:
            b = fetch_today(); cache[:] = b
        except RuntimeError:
            cut = mins(T.now() - dt.timedelta(seconds=3)); last = cache[-1][0] if cache else 554
            b = cache + [(m, *ticks[m]) for m in sorted(ticks) if last < m < cut and 555 <= m <= 929]
            if not b:
                raise
            log(f"candles failed, live price used: {len(cache)} + {len(b) - len(cache)}")
            return b
        if b and b[-1][0] >= mins(T.now()) - 1:
            break
        time.sleep(5)
    return b

# ---------------- options ----------------
def load_options():
    if not scrips:
        try:
            scrips[:] = [r for r in requests.get(SCRIP_URL, timeout=90).json() if r.get("exch_seg") == "NFO" and r.get("name") == "NIFTY" and r.get("instrumenttype") == "OPTIDX"]
            log(f"{len(scrips)} NIFTY options")
        except Exception as e:
            log("option list failed " + repr(e)[:200])
    return scrips

def expiry_of(r):
    return dt.datetime.strptime(r["expiry"], "%d%b%Y").date()

def nearest_expiry(day):
    return min((x for x in map(expiry_of, load_options()) if x >= day), default=None)

def find_option(strike, typ, expiry):
    """{symbol, token} of one contract, None when it does not exist"""
    for r in load_options():
        if expiry_of(r) == expiry and abs(float(r["strike"]) / 100 - strike) < 0.01 and r["symbol"].endswith(typ):
            return dict(symbol=r["symbol"], token=r["token"])
    return None

def option_price(r):
    try:
        return float(api["obj"].ltpData("NFO", r["symbol"], r["token"])["data"]["ltp"])
    except Exception:
        return None

def option_price_on(r, day, m):
    """price on a past day at minute m (replay test)"""
    try:
        s = dt.datetime.fromisoformat(day).replace(tzinfo=T.IST, hour=(m - 1) // 60, minute=(m - 1) % 60)
        return float(candles(r["token"], "ONE_MINUTE", s, s + dt.timedelta(minutes=1), exch="NFO")[0][4])
    except Exception:
        return None
