# Download daily OHLCV for ~NIFTY 100 stocks + NIFTY index from Angel One -> data/stocks_daily.csv.gz
import os, time, gzip, csv, datetime as dt, requests, pyotp
from SmartApi import SmartConnect

SYMS = """RELIANCE TCS HDFCBANK ICICIBANK INFY BHARTIARTL ITC SBIN LT HINDUNILVR BAJFINANCE KOTAKBANK AXISBANK ASIANPAINT
MARUTI HCLTECH SUNPHARMA TITAN ULTRACEMCO NTPC ONGC POWERGRID WIPRO NESTLEIND M&M ADANIENT ADANIPORTS JSWSTEEL TATASTEEL
COALINDIA BAJAJFINSV TECHM HDFCLIFE SBILIFE GRASIM BRITANNIA CIPLA DRREDDY EICHERMOT HEROMOTOCO DIVISLAB APOLLOHOSP INDUSINDBK
BPCL TATACONSUM SHRIRAMFIN TRENT BEL HAL BAJAJ-AUTO DMART PIDILITIND SIEMENS DLF GODREJCP DABUR HAVELLS AMBUJACEM INDIGO VEDL
TVSMOTOR CHOLAFIN BANKBARODA PNB CANBK IOC GAIL TATAPOWER ADANIPOWER ADANIGREEN JINDALSTEL HINDALCO LTIM ICICIGI ICICIPRULI
BOSCHLTD SHREECEM MOTHERSON ETERNAL JIOFIN NAUKRI IRFC PFC RECLTD TORNTPHARM ZYDUSLIFE LODHA ABB CGPOWER UNITDSPR VBL
HINDZINC MAZDOCK BAJAJHLDNG LICI ADANIENSOL BHEL SOLARINDS POLYCAB PERSISTENT DIXON MUTHOOTFIN""".split()

e = lambda k: os.environ.get(k, "").strip()
log = lambda m: print(m, flush=True)

obj = SmartConnect(api_key=e("API_KEY"))
d = obj.generateSession(e("CLIENT_ID"), e("PIN"), pyotp.TOTP(e("TOTP_SECRET")).now())
assert d and d.get("status"), d
master = requests.get("https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json", timeout=120).json()
tok = {r["symbol"][:-3]: r["token"] for r in master if r.get("exch_seg") == "NSE" and r.get("symbol", "").endswith("-EQ")}
todo = [("NIFTY50", "99926000")] + [(s, tok[s]) for s in SYMS if s in tok]
log(f"{len(todo)} symbols (missing: {[s for s in SYMS if s not in tok]})")

end = dt.datetime.now()
start = end - dt.timedelta(days=1900)
os.makedirs("data", exist_ok=True)
n = 0
with gzip.open("data/stocks_daily.csv.gz", "wt", newline="") as f:
    w = csv.writer(f); w.writerow(["sym", "date", "o", "h", "l", "c", "v"])
    for sym, t in todo:
        rows = None
        for k in range(6):
            try:
                r = obj.getCandleData({"exchange": "NSE", "symboltoken": t, "interval": "ONE_DAY",
                                       "fromdate": start.strftime("%Y-%m-%d 09:15"), "todate": end.strftime("%Y-%m-%d 15:30")})
                if r and r.get("status"):
                    rows = r.get("data") or []; break
            except Exception as ex:
                log(f"{sym} retry {k}: {repr(ex)[:80]}")
            time.sleep(2 + 2 * k)
        if not rows:
            log(f"{sym}: no data"); continue
        for x in rows:
            w.writerow([sym, x[0][:10]] + x[1:6])
        n += 1
        time.sleep(0.5)
log(f"saved {n} symbols")
