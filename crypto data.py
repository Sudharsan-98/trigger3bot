# One-time: download BTC & ETH 5-min / 15-min history -> data/crypto_<SYM>_<TF>.csv.gz
# Source 1: Binance public data (data.binance.vision, USDT perpetual futures). Source 2 (fallback): Coinbase spot candles.
import io, os, sys, time, zipfile, datetime as dt, urllib.request, json
import pandas as pd

OUT = "data"
os.makedirs(OUT, exist_ok=True)
START = dt.date(2020, 1, 1)
END = dt.date.today().replace(day=1)
log = lambda m: print(m, flush=True)

def get(url, tries=3):
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if getattr(e, "code", None) == 404:
                return None
            log(f"retry {url}: {e}")
            time.sleep(3)
    return None

def binance(sym, tf):
    frames, m = [], START
    while m < END:
        url = f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/{tf}/{sym}-{tf}-{m:%Y-%m}.zip"
        b = get(url)
        if b:
            z = zipfile.ZipFile(io.BytesIO(b))
            df = pd.read_csv(z.open(z.namelist()[0]), header=None)
            if not str(df.iloc[0, 0]).isdigit():
                df = df.iloc[1:]
            frames.append(df.iloc[:, :6])
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    if not frames:
        return None
    df = pd.concat(frames)
    df.columns = ["t", "o", "h", "l", "c", "v"]
    df["t"] = pd.to_datetime(df.t.astype("int64"), unit="ms")
    return df

def coinbase(prod, gran):
    rows, end = [], dt.datetime.utcnow()
    start_all = dt.datetime.combine(START, dt.time())
    while end > start_all:
        st = end - dt.timedelta(seconds=gran * 300)
        url = f"https://api.exchange.coinbase.com/products/{prod}/candles?granularity={gran}&start={st:%Y-%m-%dT%H:%M:%SZ}&end={end:%Y-%m-%dT%H:%M:%SZ}"
        b = get(url)
        if b:
            rows += json.loads(b)
        end = st
        time.sleep(0.35)
    df = pd.DataFrame(rows, columns=["t", "l", "h", "o", "c", "v"])
    df["t"] = pd.to_datetime(df.t, unit="s")
    return df[["t", "o", "h", "l", "c", "v"]]

for sym, prod in (("BTCUSDT", "BTC-USD"), ("ETHUSDT", "ETH-USD")):
    for tf, gran in (("15m", 900), ("5m", 300)):
        df = binance(sym, tf)
        src = "binance-futures"
        if df is None or len(df) < 1000:
            log(f"{sym} {tf}: binance failed, trying coinbase")
            df = coinbase(prod, gran)
            src = "coinbase-spot"
        df = df.drop_duplicates("t").sort_values("t")
        f = f"{OUT}/crypto_{sym}_{tf}.csv.gz"
        df.to_csv(f, index=False)
        log(f"{sym} {tf}: {len(df)} rows {df.t.min()} -> {df.t.max()} ({src}) -> {f}")
