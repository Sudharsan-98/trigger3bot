# Dhan orders for button_bot. Used only on Dhan Cloud (GitHub cannot place orders: no static IP).
# Nothing is sent unless DHAN_LIVE is exactly YES. BUY one lot with SL + target (Super Order), move SL, exit. Never sells more than is held.
import os, time, csv, io, datetime as dt
import requests

BASE = "https://api.dhan.co/v2"
SCRIP = "https://images.dhan.co/api-data/api-scrip-master.csv"
LIVE = os.environ.get("DHAN_LIVE") == "YES"
DONE = ("TRADED", "CLOSED", "TRIGGERED")
DEAD = ("REJECTED", "CANCELLED", "EXPIRED")

def tick(x):
    return max(0.05, round(round(x / 0.05) * 0.05, 2))

def _call(method, path, body=None):
    """returns (data, error text). The error text never holds the token."""
    cid, tok = os.environ.get("DHAN_CLIENT", ""), os.environ.get("DHAN_TOKEN", "")
    if method != "GET" and not LIVE:
        raise RuntimeError("DHAN_LIVE is not YES")
    if body is not None:
        body = dict(body, dhanClientId=cid)
    try:
        r = requests.request(method, BASE + path, json=body, timeout=10,
                             headers={"access-token": tok, "client-id": cid, "Accept": "application/json"})
    except requests.RequestException as e:
        return None, "NET " + type(e).__name__
    try:
        d = r.json()
    except ValueError:
        d = None
    if r.ok:
        return d, None
    e = d if isinstance(d, dict) else {}
    return None, f"{e.get('errorCode') or r.status_code}: {e.get('errorMessage') or 'error'}"

def balance():
    d, e = _call("GET", "/fundlimit")
    return (float(d.get("availabelBalance", d.get("availableBalance", 0))), None) if d else (None, e)

def contract(strike, typ, min_exp):
    """(security id, lot, expiry) of the nearest NIFTY option expiring on/after min_exp, from Dhan's own list"""
    best = None
    for r in csv.DictReader(io.StringIO(requests.get(SCRIP, timeout=60).text)):
        if r["SEM_EXM_EXCH_ID"] != "NSE" or r["SEM_INSTRUMENT_NAME"] != "OPTIDX" or not r["SEM_TRADING_SYMBOL"].startswith("NIFTY-"):
            continue
        if r["SEM_OPTION_TYPE"] != typ or abs(float(r["SEM_STRIKE_PRICE"]) - strike) > 0.01:
            continue
        exp = dt.date.fromisoformat(r["SEM_EXPIRY_DATE"][:10])
        if exp >= min_exp and (best is None or exp < best[2]):
            best = (r["SEM_SMST_SECURITY_ID"], int(float(r["SEM_LOT_UNITS"])), exp)
    return best

def find(oid=None, tag=None):
    """(order row, error). Row None + error None = Dhan does not know this order."""
    d, e = _call("GET", "/super/orders")
    if e:
        return None, e
    for x in d or []:
        if (oid and str(x.get("orderId")) == str(oid)) or (tag and x.get("correlationId") == tag):
            return x, None
    return None, None

def held(sec):
    """(quantity held now, error)"""
    d, e = _call("GET", "/positions")
    if e:
        return None, e
    return sum(int(p.get("netQty") or 0) for p in d or [] if str(p.get("securityId")) == str(sec)), None

def reason(x):
    return x.get("omsErrorDescription") or x.get("orderStatus") or "?"

def buy(sec, qty, limit, sl, target, tag, wait=12):
    """Super Order BUY. Returns dict(ok, oid, px, why, unsure). Sent at most once; never repeated on a network error."""
    b = dict(correlationId=tag, transactionType="BUY", exchangeSegment="NSE_FNO", productType="INTRADAY", orderType="LIMIT",
             securityId=str(sec), quantity=int(qty), price=tick(limit), targetPrice=tick(target), stopLossPrice=tick(sl), trailingJump=0.0)
    d, e = _call("POST", "/super/orders", b)
    oid = (d or {}).get("orderId")
    if e and not e.startswith("NET") and not e[:1] == "5":
        return dict(ok=False, oid=None, why=e, unsure=False)
    x = None; end = time.time() + wait
    while time.time() < end:
        y, e2 = find(oid, tag); x = y or x
        if x:
            oid = x["orderId"]
            if x.get("orderStatus") in DONE:
                return dict(ok=True, oid=oid, px=float(x.get("averageTradedPrice") or 0) or tick(limit), why="", unsure=False)
            if x.get("orderStatus") in DEAD:
                return dict(ok=False, oid=oid, why=reason(x), unsure=False)
        time.sleep(1)
    if not oid:
        return dict(ok=False, oid=None, why=e or "Dhan பதில் இல்ல", unsure=True)
    cancel(oid)                                       # not filled in time: take it back, then look again (it may have filled meanwhile)
    for _ in range(5):
        y, _e = find(oid); x = y or x
        if y and y.get("orderStatus") in DONE:
            return dict(ok=True, oid=oid, px=float(y.get("averageTradedPrice") or 0) or tick(limit), why="", unsure=False)
        if y and y.get("orderStatus") in DEAD:
            return dict(ok=False, oid=oid, why="விலை கிடைக்கல, order cancel ஆச்சு", unsure=False)
        time.sleep(1)
    return dict(ok=False, oid=oid, why="நிலை தெரியல", unsure=True)

def cancel(oid):
    return _call("DELETE", f"/super/orders/{oid}/ENTRY_LEG")[1]

def move_sl(oid, sl):
    return _call("PUT", f"/super/orders/{oid}", dict(orderId=str(oid), legName="STOP_LOSS_LEG", stopLossPrice=tick(sl), trailingJump=0.0))[1]

def sell_all(oid, sec, qty, ltp, tag, buy_tag=None):
    """exit now. Cancels the SL/target legs, then sells only what is really held. Returns (done, text)"""
    q, e = held(sec)
    if q == 0:
        return True, "ஏற்கனவே மூடியாச்சு (SL / target)"
    if not oid:
        x, _e = find(tag=buy_tag); oid = (x or {}).get("orderId")
    if oid:                                            # a leg left alive could sell again later (= a short): so both must be gone first
        errs = [_call("DELETE", f"/super/orders/{oid}/{leg}")[1] for leg in ("TARGET_LEG", "STOP_LOSS_LEG")]
        if any(errs):
            time.sleep(1); x, e = find(oid)
            alive = [l.get("legName") for l in (x or {}).get("legDetails") or [] if l.get("orderStatus") not in DONE + DEAD]
            if e or alive:
                return False, f"SL/target cancel ஆகல: {e or next(z for z in errs if z)}"
    time.sleep(1); q, e = held(sec)                    # a leg may have sold in this second
    if e:
        return False, e
    if q <= 0:
        return True, "ஏற்கனவே மூடியாச்சு (SL / target)"
    d, e = _call("POST", "/orders", dict(correlationId=tag, transactionType="SELL", exchangeSegment="NSE_FNO", productType="INTRADAY",
                 orderType="LIMIT", validity="DAY", securityId=str(sec), quantity=min(q, int(qty)), price=tick(ltp * 0.97), triggerPrice=0,
                 disclosedQuantity=0, afterMarketOrder=False))
    for _ in range(8):
        time.sleep(1); q, _e = held(sec)
        if q == 0:
            return True, "விற்றாச்சு"
    return False, e or "இன்னும் விற்கல"
