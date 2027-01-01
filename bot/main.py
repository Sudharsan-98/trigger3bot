# இங்க இருந்து தான் bot ஆரம்பிக்கும். ஒவ்வொரு நிமிஷமும்: candle எடு -> strategies -> rules -> message -> dashboard.
# PART: p1 = காலை job (12:32 வரை), p2 = மதிய job (3:20 வரை), replay = பழைய ஒரு நாளை test பண்ண (DAY=2026-12-24)
import os, pickle, time, datetime as dt
import angel, dashboard, pdh, rules, store, telegram, trades
import settings as C
import strategies as X
import tools as T
from tools import log, mins

PART = os.environ.get("PART", "p1")

OLD = os.path.join("data", "day.pkl")                     # earlier days' candles: the afternoon job of the same run need not ask Angel again

def old_candles(date):
    if PART == "p2" and os.path.exists(OLD):
        x = pickle.load(open(OLD, "rb"))
        if x["date"] == date:
            log("earlier candles from the morning job"); return x
    x = dict(date=date, m3=angel.history_3m(), m1=angel.history_1m(), daily=angel.daily())
    if PART != "replay":
        os.makedirs("data", exist_ok=True); pickle.dump(x, open(OLD, "wb"))
    return x

class Day:
    """everything known before today's market opens"""
    def __init__(self, day):
        self.day, self.date = day, day.isoformat()
        old = old_candles(self.date); self.old3 = {d: [dict(zip("mohlc", x)) for x in b] for d, b in old["m3"].items() if d < self.date}
        angel.load_options()
        self.days = sorted(self.old3) + [self.date]; self.month = self.date[:7]
        self.regime = pdh.regime_on(self.old3, self.days[:-1], self.month)
        self.ctx = X.day_facts(self.date, old["m1"], old["daily"], angel.nearest_expiry(day) == day)
        self.seen = (None, [])
        log(f"ATR {self.ctx['atr']:.0f}, yesterday {self.ctx['prev']}, expiry {self.ctx['expiry']}, trend {self.ctx['trend']}")

    def pdh_trades(self, b):
        """today's trades of the PDH bot"""
        b3 = [dict(zip("mohlc", x)) for x in X.agg(b, 3, b[-1][0] + 1)]
        if not b3:
            return []
        return [dict(t) for t in pdh.run_month({**self.old3, self.date: b3}, self.days, self.month, live=True, regime=self.regime)[0] if t["D"] == self.date]

def step(D, b, now_min):
    """one minute: b = today's finished candles"""
    upto = b[-1][0] + 1; S = trades.S; key = (upto - 555) // 3
    if D.seen[0] != key:
        D.seen = (key, D.pdh_trades(b))
    items = rules.book([dict(t) for t in D.seen[1]], b, upto, D.ctx, S["dec"])
    for it in items:
        if it["skip"] and it["state"] == "pending":
            continue                                      # not final before the entry candle has opened
        rules.decide(S["dec"], it, upto)
        if it["skip"] or it.get("hold"):                  # hold: joined to the open trade, trades.follow() tells it
            continue
        if it["id"] not in S["tr"]:
            trades.new_signal(it, D.day, now_min)
        if not S["tr"][it["id"]]["closed"]:
            trades.follow(it, S["tr"][it["id"]])
    log(f"{T.hhmm(upto)} | " + (", ".join(f"{x['key']}:{x['state']}{'(skip)' if x['skip'] else ''}" for x in items) or "-"))

def live():
    end = C.MORNING_END if PART == "p1" else C.DAY_END; day = T.now().date()
    if mins(T.now()) >= end or day.weekday() > 4:
        log("nothing to do now"); return
    angel.login(); trades.load_state(day.isoformat()); D = Day(day)
    if PART == "p1":
        trades.say_once(f"Bot ON ({day.day} {day:%b})")
    try:
        while mins(T.now()) < end:
            try:
                m = mins(T.now()); b = angel.today() if m >= 556 else []
                if not b and m >= 600:
                    if PART == "p1": trades.say_once("இன்று market leave")
                    return
                if b:
                    step(D, b, m); dashboard.update(b, D.ctx, day, D.pdh_trades)
            except Exception as e:
                log("ERROR " + repr(e)[:300])
                if any(w in repr(e).lower() for w in ("token", "session", "unauthor")):
                    try: angel.login()
                    except Exception: log("relogin failed")
            telegram.flush()
            angel.wait(max(3, (63 - T.now().second) % 60 or 60))      # next minute + 3 seconds
        if PART == "p2":
            telegram.say(trades.summary_text())
    finally:
        trades.save_state(); telegram.flush()

def replay():
    """TEST: one finished day, minute by minute, through the same code as live(), with real candles and real option prices"""
    date = os.environ.get("DAY", "").strip() or T.now().date().isoformat(); day = dt.date.fromisoformat(date); clk = [930]
    T.now = lambda: dt.datetime(day.year, day.month, day.day, clk[0] // 60, clk[0] % 60, 5, tzinfo=T.IST)
    log(f"GitHub copy: {store.write('test.json', dict(day=date)) and store.read('test.json') == dict(day=date)}")
    store.TOKEN = ""                                       # a test never touches today's state.json
    angel.login(); full = angel.fetch_today(tries=10)
    if len(full) < 300:
        telegram.say(f"🧪 {date}: market data இல்ல"); return
    angel.option_price = lambda r: angel.option_price_on(r, date, clk[0]); near = angel.nearest_expiry
    angel.nearest_expiry = lambda d: day if d == day and day.weekday() == 1 else near(d)       # a finished expiry (Tuesday) is no longer in the list
    clk[0] = 552; trades.S.update(day=date, tr={}, rd={}, dec={}); D = Day(day); say = telegram.say
    telegram.say = lambda text: say(f"🧪 TEST {day.day} {day:%b}, {T.clock12(clk[0])}\n{text}")
    for m in range(556, C.DAY_END + 1):
        clk[0] = m; step(D, [x for x in full if x[0] < m], m)
    telegram.say(trades.summary_text())

if __name__ == "__main__":
    if not telegram.TOKEN or not telegram.CHAT:
        raise SystemExit("TELEGRAM_TOKEN / TELEGRAM_CHAT_ID missing")
    replay() if PART == "replay" else live()
