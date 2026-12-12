# Regime known at previous close -> does it predict today? and do 5m entries in the regime direction make money? (1-min path)
import gzip,csv,collections
exec(open('research/y2026_entry_types.py').read().split("R=collections.defaultdict")[0])
cl={D:M1[D][-1][4] for D in DL};hi={D:max(x[2] for x in M1[D]) for D in DL};lo={D:min(x[3] for x in M1[D]) for D in DL};op={D:M1[D][0][1] for D in DL}
ema={};e=None
for D in DL: e=cl[D] if e is None else cl[D]*2/21+e*19/21; ema[D]=e
def regime(i,how):
    p=DL[i-1]
    if i<25: return 0
    if how=='EMA20':
        up=cl[p]>ema[p] and ema[p]>ema[DL[i-6]];dn=cl[p]<ema[p] and ema[p]<ema[DL[i-6]]
        return 1 if up else -1 if dn else 0
    if how=='5d move 1%':
        mv=(cl[p]-cl[DL[i-6]])/cl[DL[i-6]]*100
        return 1 if mv>1 else -1 if mv<-1 else 0
    if how=='HH-HL 3d':
        a,b,c=DL[i-1],DL[i-2],DL[i-3]
        if hi[a]>hi[b]>hi[c] or (hi[a]>hi[b] and lo[a]>lo[b]): return 1
        if lo[a]<lo[b]<lo[c] or (hi[a]<hi[b] and lo[a]<lo[b]): return -1
        return 0
print("1) Does yesterday's regime predict TODAY? (today open->close, 25k pts)")
for how in ('EMA20','5d move 1%','HH-HL 3d'):
    for per,lo_,hi_ in (('23-25','2023','2026'),('2026','2026','2027')):
        g=collections.defaultdict(list)
        for i,D in enumerate(DL):
            if not(lo_<=D<hi_): continue
            K=op[D]/25000;g[regime(i,how)].append((cl[D]-op[D])/K)
        print(f"  {how:11} {per}: "+' | '.join(f"{ {1:'UP',-1:'DOWN',0:'CONSOL'}[k]} {len(v)}d avg {sum(v)/len(v):+5.1f} up-days {sum(x>0 for x in v)/len(v):.0%}" for k,v in sorted(g.items(),reverse=True)))
print("\n2) 5m-close entries ONLY in regime direction (UP->CE, DOWN->PE, CONSOL->both / skip), 2R target, SL candle extreme")
for how in ('EMA20','5d move 1%','HH-HL 3d'):
    acc=collections.defaultdict(lambda:collections.defaultdict(list))
    for i,D in enumerate(DL):
        if D<'2023-01-01': continue
        rg=regime(i,how);b=M1[D];K=b[0][1]/25000;per='26' if D>='2026' else '23-25'
        for nm,lst in sigs(i,D).items():
            for em,s,ent,sl in lst:
                v=path(b,em,s,ent,sl,2,K)
                if v is None: continue
                tag='WITH' if rg==s else 'AGAINST' if rg==-s else 'CONSOL'
                acc[(nm,tag)][per].append(v)
    print(f" --- regime: {how}")
    for (nm,tag),dd in sorted(acc.items()):
        if tag=='AGAINST': continue
        a,b_=dd['23-25'],dd['26']
        f=lambda X:f"{len(X):4} avg {sum(X)/max(1,len(X)):+5.1f}"
        flag=' <==' if a and b_ and sum(a)/len(a)>0 and sum(b_)/len(b_)>0 else ''
        print(f"   {nm:32} {tag:6} | 23-25 {f(a)} | 2026 {f(b_)}{flag}")
