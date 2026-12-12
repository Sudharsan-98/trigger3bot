# First-candle retest (fc_engine, unchanged) on NIFTY / BANKNIFTY / SENSEX 5m, 2023-2026. Points scaled to NIFTY-25k equivalent, cost 5.
import gzip,csv,collections,sys
sys.path.insert(0,'/home/claude/trigger3bot'); import fc_engine as F
def load(f):
    d=collections.defaultdict(list)
    for r in list(csv.reader(gzip.open(f,'rt')))[1:]:
        D,m,o,h,l,c=r
        if D>='2023-01-01' and 555<=int(m)<=925: d[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m)))
    return d
res={}
for name in ('nifty','banknifty','sensex'):
    d=load(f'data/{name}5m.csv.gz');T=[]
    for D in sorted(d):
        if len(d[D])<60: continue
        r=F.fc_day(d[D],step=5)
        if r and r['state']=='closed': T.append((D,r['pts']/r['K']-5,r['side'],r['em']))
    res[name]=T
    Y=collections.defaultdict(float);M=collections.defaultdict(float)
    for D,v,s,m in T: Y[D[:4]]+=v;M[D[:7]]+=v
    print(f"{name:10} {len(T):3}tr win{sum(v>0 for _,v,*_ in T)/len(T):4.0%} avg{sum(v for _,v,*_ in T)/len(T):+5.1f} total{sum(Y.values()):+6.0f} | "+' '.join(f"{y}:{v:+.0f}" for y,v in sorted(Y.items()))+f" | +months {sum(v>0 for v in M.values())}/{len(M)} worst {min(M.values()):+.0f}")
# overlap: same day & same side as NIFTY
nd={D:s for D,v,s,m in res['nifty']}
for name in ('banknifty','sensex'):
    same=[v for D,v,s,m in res[name] if nd.get(D)==s]; diff=[v for D,v,s,m in res[name] if D not in nd]
    print(f"{name}: same day+side as NIFTY trade {len(same)} ({sum(same):+.0f}) | days NIFTY had no trade {len(diff)} ({sum(diff):+.0f})")
