# சின்ன உதவிகள்: நேரம், log
import datetime as dt

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

def now():
    return dt.datetime.now(IST)

def mins(t):
    """9:15 -> 555"""
    return t.hour * 60 + t.minute

def hhmm(m):
    return f"{m // 60}:{m % 60:02d}"

def clock12(m):
    """825 -> 1:45"""
    return f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d}"

def log(msg):
    print(f"{now():%H:%M:%S}  {msg}", flush=True)
