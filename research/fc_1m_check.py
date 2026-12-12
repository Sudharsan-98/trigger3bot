# First candle on 1-MIN data (what the live bot sees) vs 5-min backtest. NIFTY-25k-equivalent pts, cost 5.
import gzip,csv,collections,sys
sys.path.insert(0,'/home/claude/trigger3bot'); import fc_engine as F
def load(f,step):
    d=collections.defaultdict(list)
    for D,m,o,h,l,c in list(csv.reader(gzip.open(f,'rt')))[1:]:
        if D>='2023-01-01' and 555<=int(m)<=929: d[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m),step=step))
    return d
def run(d,step):
    T={}
    for D in sorted(d):
        if len(d[D])<(60 if step==5 else 300): continue
        r=F.fc_day(d[D],step=step)
        if r and r['state']=='closed': T[D]=(r['pts']/r['K']-5,r['side'])
    return T
def show(nm,T):
    Y=collections.defaultdict(float)
    for D,(v,s) in T.items(): Y[D[:4]]+=v
    print(f"{nm:22} {len(T):3}tr win{sum(v>0 for v,_ in T.values())/max(1,len(T)):4.0%} avg{sum(v for v,_ in T.values())/max(1,len(T)):+5.1f} total{sum(Y.values()):+6.0f} | "+' '.join(f"{y}:{v:+.0f}" for y,v in sorted(Y.items())))
for name,f1 in sys.argv[1:]and [a.split('=') for a in sys.argv[1:]]:
    T5=run(load(f'data/{name}5m.csv.gz',5),5); T1=run(load(f1,1),1)
    show(name+" 5-min",T5); show(name+" 1-min (live)",T1)
    common=set(T5)&set(T1)
    print(f"   days in both {len(common)}, only 5m {len(set(T5)-set(T1))}, only 1m {len(set(T1)-set(T5))} (only-1m P&L {sum(T1[D][0] for D in set(T1)-set(T5)):+.0f})")
