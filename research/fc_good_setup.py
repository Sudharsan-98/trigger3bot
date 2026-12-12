# Which first-candle trades deserve 2 lots? Test definitions known at entry time. NIFTY & BANKNIFTY 5m 2023-2026.
exec(open('research/fc_other_index.py').read().split("res={}")[0])
import collections
LOT={'nifty':65,'banknifty':30}
for name in ('nifty','banknifty'):
    d=load(f'data/{name}5m.csv.gz')
    # include 2022 tail for history
    import gzip,csv
    full=collections.defaultdict(list)
    for D,m,o,h,l,c in list(csv.reader(gzip.open(f'data/{name}5m.csv.gz','rt')))[1:]:
        if 555<=int(m)<=925: full[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m)))
    DL=sorted(k for k in full if len(full[k])>=60)
    cl={D:full[D][-1]['c'] for D in DL};hi={D:max(b['h'] for b in full[D]) for D in DL};lo={D:min(b['l'] for b in full[D]) for D in DL}
    ema={};e=None
    for D in DL: e=cl[D] if e is None else cl[D]*2/21+e*19/21; ema[D]=e
    rows=[]
    for i,D in enumerate(DL):
        if D<'2023-01-01' or i<21: continue
        r=F.fc_day(full[D],step=5)
        if not(r and r['state']=='closed'): continue
        p=DL[i-1];s=r['side'];o=full[D][0]['o'];K=r['K']
        avgr=sum(hi[DL[k]]-lo[DL[k]] for k in range(i-20,i))/20
        f=full[D][0]
        rows.append(dict(D=D,v=r['pts']/K-5,
            trend=(ema[p]-ema[DL[i-6]])*s>0,
            trend5=(cl[p]-cl[DL[i-6]])*s>0,
            aplus=(o<lo[p] or o>hi[p] or (f['h']-f['l'])>0.25*avgr),
            gapdir=((o-cl[p])*s>0),
            smallR=r['R']/K<14))
    print(f"===== {name} {len(rows)} trades, avg {sum(x['v'] for x in rows)/len(rows):+.1f}")
    for k in ('trend','trend5','aplus','gapdir','smallR'):
        g=[x['v'] for x in rows if x[k]];n=[x['v'] for x in rows if not x[k]]
        gy=collections.defaultdict(float)
        for x in rows:
            if x[k]: gy[x['D'][:4]]+=x['v']
        print(f"  {k:7} GOOD {len(g):3}tr avg {sum(g)/max(1,len(g)):+5.1f} (yrs {' '.join(f'{y[2:]}:{v:+.0f}' for y,v in sorted(gy.items()))}) | NORMAL {len(n):3}tr avg {sum(n)/max(1,len(n)):+5.1f}")
