# Trades that sat in one place for 2+ hours after entry (2022-09..2026-12, 1,053 trades, realistic option P&L model A)
import csv,gzip,collections
M1=collections.defaultdict(dict)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D][int(m)]=(float(o),float(h),float(l),float(c))
R=list(csv.DictReader(open('/home/claude/NIFTY_7setups_option_trades.csv')))
hm=lambda s:int(s[:2])*60+int(s[3:])
rows=[]
for r in R:
    D=r['date'];t0=hm(r['entry_time']);t1=hm(r['exit_time']);s=1 if r['side']=='CE' else -1
    if t1-t0<120: continue                       # trade did not even last 2 hours
    bars=[M1[D][m] for m in range(t0,t0+120) if m in M1[D]]
    ent=bars[0][0];K=ent/25000
    hi=max(b[1] for b in bars);lo=min(b[2] for b in bars);c120=bars[-1][3]
    rows.append(dict(r,band=(hi-lo)/K,move120=(c120-ent)*s/K,v=float(r['option_pnl_A'])))
print(f"trades held 2h+: {len(rows)} of {len(R)}")
def show(nm,X):
    Y=collections.Counter(x['date'][:4] for x in X)
    print(f"{nm:52} n{len(X):4} win{sum(x['v']>0 for x in X)/max(1,len(X)):4.0%} total Rs{sum(x['v'] for x in X)/1000:+6.0f}k | per year {dict(sorted(Y.items()))}")
show("A) 2h range (high-low) < 60 pts",[x for x in rows if x['band']<60])
show("B) 2h range < 80 pts",[x for x in rows if x['band']<80])
show("C) after 2h NIFTY within +-20 pts of entry",[x for x in rows if abs(x['move120'])<=20])
show("D) after 2h NIFTY within +-30 pts of entry",[x for x in rows if abs(x['move120'])<=30])
show("   (rest of 2h+ trades, moved more)",[x for x in rows if abs(x['move120'])>30])
print("\nC) by setup:")
for s in sorted({x['setup'] for x in rows}):
    X=[x for x in rows if x['setup']==s and abs(x['move120'])<=20]
    if X: show("   "+s,X)
print("\nC) what happened after 2h (final NIFTY points):")
X=[x for x in rows if abs(x['move120'])<=20];fin=[float(x['nifty_points']) for x in X]
print(f"   ended +50 or more: {sum(f>=50 for f in fin)} | between -50..+50: {sum(-50<f<50 for f in fin)} | -50 or worse: {sum(f<=-50 for f in fin)}")
import math,datetime
def dte(D):
    d=datetime.date.fromisoformat(D);wd=3 if d<datetime.date(2025,9,1) else 1;n=(wd-d.weekday())%7;n=n if n>0 else 7
    return n if n>=4 else n+7
X=[x for x in rows if abs(x['move120'])<=20 and x['setup']!='Midday Breakout']
held=sum(x['v'] for x in X)
cut=sum((0.65*x['move120']*float(x['nifty_points'] and 1)-9/math.sqrt(dte(x['date']))*2-2)*65*int(x['lots']) for x in X)
print(f"\nC) without Midday: n{len(X)} | hold to normal exit Rs{held/1000:+.0f}k | exit at 2h instead Rs{cut/1000:+.0f}k")
