# Download NIFTY 50 3-minute bars (Sep 2022 -> today) from Angel One -> data/nifty3m.csv.gz
# Used for backtests (research only, the live bot does not read this file).
import os, time, gzip, csv, datetime as dt, pyotp
from SmartApi import SmartConnect

e = lambda k: os.environ.get(k, "").strip()
log = lambda m: print(m, flush=True)
IVL = e("INTERVAL") or "THREE_MINUTE"
SYM = e("SYMBOL") or "NIFTY"
EXCH, TOKEN = {"NIFTY": ("NSE", "99926000"), "BANKNIFTY": ("NSE", "99926009"), "SENSEX": ("BSE", "99919000")}[SYM]
base = SYM.lower()
OUT = f"data/{base}3m.csv.gz" if IVL == "THREE_MINUTE" else f"data/{base}5m.csv.gz" if IVL == "FIVE_MINUTE" else f"data/{base}_{IVL.lower()}.csv.gz"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

obj = SmartConnect(api_key=e("API_KEY"))
s = obj.generateSession(e("CLIENT_ID"), e("PIN"), pyotp.TOTP(e("TOTP_SECRET")).now())
assert s and s.get("status"), s

def candles(start, end):
    p = {"exchange": EXCH, "symboltoken": TOKEN, "interval": IVL,
         "fromdate": start.strftime("%Y-%m-%d %H:%M"), "todate": end.strftime("%Y-%m-%d %H:%M")}
    last = None
    for k in range(6):
        try:
            r = obj.getCandleData(p)
            if r and r.get("status"):
                return r.get("data") or []
            last = r
        except Exception as ex:
            last = repr(ex)[:200]
        log(f"retry {k + 1}: {last}")
        time.sleep(5 + 5 * k)
    raise RuntimeError(last)

start = dt.datetime(2022, 9, 1)
end = dt.datetime.now(IST).replace(tzinfo=None)
rows = []
cur = start
while cur < end:
    nxt = min(cur + dt.timedelta(days=25 if IVL != "ONE_MINUTE" else 25), end)
    got = candles(cur.replace(hour=9, minute=15), nxt.replace(hour=15, minute=30))
    log(f"{cur:%Y-%m-%d} .. {nxt:%Y-%m-%d}: {len(got)} bars")
    rows += got
    cur = nxt + dt.timedelta(days=1)
    time.sleep(0.6)

os.makedirs("data", exist_ok=True)
seen = set()
with gzip.open(OUT, "wt", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "min", "o", "h", "l", "c"])
    for t, o, h, l, c, *_ in rows:
        ts = dt.datetime.fromisoformat(t).astimezone(IST)
        m = ts.hour * 60 + ts.minute
        key = (ts.date().isoformat(), m)
        if m < 555 or m > 929 or key in seen:
            continue
        seen.add(key)
        w.writerow([key[0], m, o, h, l, c])
log(f"saved {len(seen)} bars, {len({k[0] for k in seen})} days")
