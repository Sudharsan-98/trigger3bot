import csv,collections,math,io,contextlib
R=list(csv.DictReader(open('/home/claude/NIFTY_7setups_option_trades.csv')))
for r in R: r['v']=float(r['option_pnl_A']);r['m']=int(r['entry_time'][:2])*60+int(r['entry_time'][3:])
def rep(nm,keep):
    K=[r for r in R if keep(r)];Y=collections.defaultdict(float);eq=pk=dd=0
    for r in K: Y[r['date'][:4]]+=r['v'];eq+=r['v'];pk=max(pk,eq);dd=min(dd,eq-pk)
    tr=sum(v for y,v in Y.items() if y<'2025');te=sum(v for y,v in Y.items() if y>='2025')
    print(f"{nm:44} n{len(K):4} Rs{eq/1e5:+.2f}L DD{dd/1000:+.0f}k | 22-24 {tr/1000:+.0f}k 25-26 {te/1000:+.0f}k | "+' '.join(f"{y[2:]}:{v/1000:+.0f}k" for y,v in sorted(Y.items())))
rep("BASE",lambda r:True)
rep("1) no PE in 20-day up-trend",lambda r:not(r['side']=='PE' and r['trend20']=='up'))
rep("1b) no PE in up-trend (except PDH bot)",lambda r:not(r['side']=='PE' and r['trend20']=='up' and r['setup']!='PDH bot'))
for s in sorted({r['setup'] for r in R}):
    X=[r for r in R if r['setup']==s and r['side']=='PE' and r['trend20']=='up']
    if X: print(f"     PE-in-uptrend {s:16} n{len(X):3} Rs{sum(r['v'] for r in X)/1000:+.0f}k (22-24 {sum(r['v'] for r in X if r['date']<'2025')/1000:+.0f}k, 25-26 {sum(r['v'] for r in X if r['date']>='2025')/1000:+.0f}k)")
# 2) stop for the day after first loss
by=collections.defaultdict(list)
for r in R: by[r['date']].append(r)
skip=set()
for D,L in by.items():
    L.sort(key=lambda r:r['m']);lost=False
    for r in L:
        if lost: skip.add(id(r))
        if r['v']<0: lost=True
rep("2) stop the day after the first losing trade",lambda r:id(r) not in skip)
import gzip
C={}
for D,m,o,h,l,c in csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')):
    if m=='929' or m.isdigit(): C[D]=float(c)
DL=sorted(C);cl=[C[d] for d in DL]
def reg(th,n=20):
    ema=None;out={}
    for i,D in enumerate(DL):
        if i>n: pc=cl[i-1];r=pc/cl[i-1-n]-1;out[D]='up' if r>th and pc>ema else 'down' if r<-th and pc<ema else 'range'
        ema=cl[i] if ema is None else ema+(cl[i]-ema)*2/(n+1)
    return out
print("\nneighbours of rule 1 (skip PE when up-trend):")
for n in (10,20,30):
    for th in (0.01,0.015,0.02,0.025,0.03):
        G=reg(th,n);rep(f"   lookback {n}d, threshold {th:.1%}",lambda r:not(r['side']=='PE' and G.get(r['date'])=='up'))
print("\nmirror: skip CE in down-trend")
rep("   no CE in 20d down-trend",lambda r:not(r['side']=='CE' and r['trend20']=='down'))
rep("   both rules",lambda r:not(r['side']=='PE' and r['trend20']=='up') and not(r['side']=='CE' and r['trend20']=='down'))
