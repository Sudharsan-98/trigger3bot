# End-to-end test of bot_v2.live() with a fake clock + fake Angel, on real 1-min history. Compares messages with the backtest.
import sys,json,gzip,csv,collections,datetime as dt,os
sys.path.insert(0,'/home/claude/trigger3bot')
os.environ['TELEGRAM_TOKEN']='x'
import pdh_bot as P, bot_v2 as B, v2_engine as V
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D].append((int(m),float(o),float(h),float(l),float(c)))
a3=json.load(open('/home/claude/bt/a3.json'))
H3={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in a3.items() if len(v)>=100}
CLK={'t':None};MSG=[]
P.now=lambda: CLK['t']; B.now=P.now
P.tg=lambda m: MSG.append((CLK['t'].strftime('%H:%M'),m)); B.tg=P.tg
P.log=lambda m: None; B.log=P.log
P.mark_run=lambda: None; P.load_scrips=lambda *a,**k: []
P.find_option=lambda *a,**k: None; P.opt_ltp=lambda *a: None; P.opt_price_at=lambda *a: None
def nexp(ref=None,name="NIFTY"):
    d=ref
    while True:
        wd=3 if d<dt.date(2025,9,1) else 1
        if d.weekday()==wd: break
        d+=dt.timedelta(days=1)
    x=d
    while x.isoformat() not in M1 and x>d-dt.timedelta(days=4): x-=dt.timedelta(days=1)
    return x
P.nearest_expiry=nexp
def fake_today(obj):
    t=CLK['t'];D=t.date().isoformat();cut=P.mins(t)
    return [dict(m=x[0],o=x[1],h=x[2],l=x[3],c=x[4]) for x in M1[D] if x[0]+1<=cut]
P.today_bars_1m=lambda obj,token=None: fake_today(obj)
P.setup_days=lambda obj: {d:b for d,b in H3.items() if d<CLK['t'].date().isoformat()}
B.history_1m=lambda obj,cal_days=45: {d:M1[d] for d in sorted(M1) if d<CLK['t'].date().isoformat() and len(M1[d])>=300}
B.daily_closes=lambda obj,cal_days=120: [(d,M1[d][-1][4]) for d in sorted(M1) if len(M1[d])>=300]
import time
def fsleep(s): CLK['t']+=dt.timedelta(seconds=s)
B.time.sleep=fsleep; P.time.sleep=fsleep
P.END_MIN=920;P.RESP_START=0
ref=collections.defaultdict(list)
for r in csv.DictReader(open('/home/claude/final_trades.csv')): ref[r['date']].append(r)
days=sys.argv[1:] or ['2026-12-03','2026-12-10','2026-12-11','2026-12-01','2026-11-30']
for D in days:
    MSG.clear();CLK['t']=dt.datetime.fromisoformat(D+'T09:05:00').replace(tzinfo=P.IST)
    B.live(None)
    print(f"\n===== {D} =====")
    for tm,m in MSG: print(f"[{tm}] "+m.replace('\n',' | '))
    print("-- backtest:",[(r['setup'],r['side'],P.hhmm(int(r['t_in'])),P.hhmm(int(r['t_out'])),r['why'],round(float(r['points']))) for r in ref[D]])
