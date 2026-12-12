exec(open('research/fc_other_index.py').read().split("res={}")[0])
import collections
LOT={'nifty':65,'banknifty':30};DELTA=0.65;LOTS=3
TR={}
for name in ('nifty','banknifty'):
    d=load(f'data/{name}5m.csv.gz');TR[name]={}
    for D in sorted(d):
        if len(d[D])<60: continue
        r=F.fc_day(d[D],step=5)
        if r and r['state']=='closed':
            rs=(r['pts']-5*r['K'])*DELTA*LOT[name]*LOTS
            TR[name][D]=dict(s=r['side'],em=r['em'],xm=r['xm'],pts=r['pts']/r['K']-5,rs=rs,why=r['why'])
N,B=TR['nifty'],TR['banknifty']
both=sorted(set(N)&set(B))
same=[D for D in both if N[D]['s']==B[D]['s']];opp=[D for D in both if N[D]['s']!=B[D]['s']]
print(f"NIFTY trade days {len(N)}, BANKNIFTY trade days {len(B)}")
print(f"  both on same day: {len(both)} (same direction {len(same)}, opposite {len(opp)})")
print(f"  only NIFTY: {len(set(N)-set(B))}   only BANKNIFTY: {len(set(B)-set(N))}")
dt=[abs(N[D]['em']-B[D]['em']) for D in same]
print(f"  same-day same-dir entry time gap: same minute {sum(x==0 for x in dt)}, <=10 min {sum(x<=10 for x in dt)}, >10 min {sum(x>10 for x in dt)}")
ww=sum(1 for D in same if N[D]['pts']>0 and B[D]['pts']>0);ll=sum(1 for D in same if N[D]['pts']<0 and B[D]['pts']<0)
print(f"  on same days: both won {ww}, both lost {ll}, one won one lost {len(same)-ww-ll}")
print(f"  P&L only-NIFTY days Rs{sum(N[D]['rs'] for D in set(N)-set(B)):+,.0f} | only-BN days Rs{sum(B[D]['rs'] for D in set(B)-set(N)):+,.0f} | both days N Rs{sum(N[D]['rs'] for D in both):+,.0f} BN Rs{sum(B[D]['rs'] for D in both):+,.0f}")
months=sorted({D[:7] for D in list(N)+list(B)})
print("\nmonth   | NIFTY tr  Rs      | BANKNIFTY tr  Rs   | TOTAL Rs")
Y=collections.defaultdict(lambda:[0,0])
for mo in months:
    n=[v['rs'] for D,v in N.items() if D[:7]==mo];b=[v['rs'] for D,v in B.items() if D[:7]==mo]
    Y[mo[:4]][0]+=sum(n);Y[mo[:4]][1]+=sum(b)
    print(f"{mo} | {len(n):2} {sum(n):+8,.0f} | {len(b):2} {sum(b):+8,.0f} | {sum(n)+sum(b):+8,.0f}")
for y,(a,b) in sorted(Y.items()): print(f"{y}: NIFTY Rs{a:+,.0f}  BANKNIFTY Rs{b:+,.0f}  total Rs{a+b:+,.0f}")
tn=sum(v['rs'] for v in N.values());tb=sum(v['rs'] for v in B.values())
mpos=sum(1 for mo in months if sum(v['rs'] for D,v in list(N.items())+list(B.items()) if D[:7]==mo)>0)
print(f"ALL: NIFTY Rs{tn:+,.0f}  BANKNIFTY Rs{tb:+,.0f}  total Rs{tn+tb:+,.0f}  | combined + months {mpos}/{len(months)}")
