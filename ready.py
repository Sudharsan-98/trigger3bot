# "Get ready" part of the dashboard: which setup could give an entry in the next minutes.
# Method: today's real candles + a few possible next 15 minutes (NIFTY goes up / down / stays) are put through the
# SAME code that makes the real signals. A setup that fires in one of them is "coming".
import bot_v2 as B
import v2_engine as V

HORIZON = 15                                   # minutes looked ahead
def paths(x):
    """[(points at minute 5, points at minute 10-15)] sorted by how far NIFTY has to move"""
    p = [(0, 0), (x / 2, x / 2), (-x / 2, -x / 2), (x, x), (-x, -x), (x / 2, 0), (-x / 2, 0), (x / 2, -x / 2), (-x / 2, x / 2),
         (x, x / 2), (-x, -x / 2), (x, 0), (-x, 0), (x, -x / 2), (-x, x / 2)]
    return sorted(p, key=lambda q: abs(q[0]) + abs(q[1] - q[0]))

def extend(b, a, z, n=HORIZON):
    out = list(b); m, c = b[-1][0], b[-1][4]; o = c
    for i in range(1, n + 1):
        t = a * i / 5 if i <= 5 else a + (z - a) * (i - 5) / 5 if i <= 10 else z
        q = c + t; out.append((m + i, o, max(o, q), min(o, q), q)); o = q
    return out

def coming(b, ctx, reg, pdh_of, known, x):
    """{(key, side): predicted trade}. pdh_of(bars) -> PDH bot trades of today; known = ids of signals already seen"""
    upto = b[-1][0] + 1; got = {}
    if upto >= V.LATE:
        return got
    for a, z in paths(x):
        b2 = extend(b, a, z)
        for it in B.book([dict(t) for t in pdh_of(b2)], b2, b2[-1][0] + 1, ctx, reg):
            k = ("gapc" if it["key"] == "gapp" else it["key"], it["side"])
            if not it["skip"] and it["t_in"] >= upto and it["id"] not in known and k not in got:
                got[k] = it
    return got
