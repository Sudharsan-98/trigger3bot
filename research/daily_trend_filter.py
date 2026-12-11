# 1) Does daily trend direction help our intraday trades (bot + first candle)?
exec(open('bot_plus_fc.py').read().split('print("from"')[0])
import collections
FC3=[dict(a,v=a['v']*3,side=a['side']) for a in fc_trades()]
# side for bot trades
raw_tr={}
for m in months:
    if DL.index(next(x for x in DL if x.startswith(m)))<270: continue
    for t in E.run_month(days,DL,m)[0]:
        if not t.get('open'): raw_tr[(t['D'],t['em'])]=t['side']
for t in BOT: t['side']=raw_tr.get((t['D'],t['em']),0)
cl={D:days[D][-1]['c'] for D in DL}; hi={D:max(b['h'] for b in days[D]) for D in DL}; lo={D:min(b['l'] for b in days[D]) for D in DL}
ema={};e=None
for D in DL:
    e=cl[D] if e is None else cl[D]*2/21+e*19/21; ema[D]=e
def trend(D,how):
    i=DL.index(D); p=DL[i-1]
    if how=='ema20': return 1 if cl[p]>ema[p] else -1
    if how=='5d': return 1 if cl[p]>cl[DL[i-6]] else -1
    if how=='hhhl':
        a,b=DL[i-1],DL[i-2]
        if hi[a]>hi[b] and lo[a]>lo[b]: return 1
        if hi[a]<hi[b] and lo[a]<lo[b]: return -1
        return 0
    if how=='ema20slope': return 1 if ema[p]>ema[DL[i-6]] else -1
for name,T in (("BOT",BOT),("FIRST CANDLE x3",FC3)):
    print("=====",name,len(T),"trades, total",round(sum(t['v'] for t in T)))
    for how in ('ema20','ema20slope','5d','hhhl'):
        w=[t for t in T if t['side'] and trend(t['D'],how)==t['side']]
        a=[t for t in T if t['side'] and trend(t['D'],how)==-t['side']]
        n=[t for t in T if t['side'] and trend(t['D'],how)==0]
        f=lambda X:f"{len(X):4}tr {sum(x['v'] for x in X):+7.0f} (avg {sum(x['v'] for x in X)/max(1,len(X)):+5.1f}, 23-26 {sum(x['v'] for x in X if x['D']>='2023'):+6.0f})"
        print(f"  {how:10} WITH trend {f(w)} | AGAINST {f(a)}"+(f" | flat {f(n)}" if n else ""))
print("===== lot sizing by daily trend")
summ(BOT+FC3,"current Bot+FC3")
for how in ('5d','hhhl','ema20'):
    B2=[dict(t,v=t['v']*(2 if t['side'] and trend(t['D'],how)==t['side'] else 1)) for t in BOT]
    summ(B2+FC3,f"Bot x2 with {how} trend + FC3")
    B3=[dict(t,v=t['v']*(1 if t['side'] and trend(t['D'],how)==t['side'] else 0.5)) for t in BOT]
    summ(B3+FC3,f"Bot x0.5 against {how} trend + FC3")
# 2) daily swing zones -> intraday 5m rejection
print("===== daily swing zones (pivot H/L of last 40 days, +-2 day), 5m rejection")
def zones(i,k=2,look=40):
    Z=[]
    for j in range(max(k,i-look),i-k):
        D=DL[j]
        if all(hi[D]>hi[DL[j+d]] for d in range(-k,k+1) if d) : Z.append(('R',hi[D]))
        if all(lo[D]<lo[DL[j+d]] for d in range(-k,k+1) if d) : Z.append(('S',lo[D]))
    return Z
def zone_trades(rr=2,tol=10,first_only=True,with_trend=None):
    T=[]
    for i in range(45,len(DL)):
        D=DL[i]
        if D[:7]<start: continue
        t=five(days[D]);K=t[0][0]/25000;used=set();n=0
        Z=zones(i)
        for j in range(1,len(t)-1):
            x=t[j]
            if x[4]<570 or x[4]>840 or n>=2: continue
            for typ,v in Z:
                if v in used: continue
                s=-1 if typ=='R' else 1
                if with_trend and trend(D,with_trend)!=s: continue
                touched=(x[1]>=v-tol*K and x[3]<v-tol*K and x[3]<x[0]) if s<0 else (x[2]<=v+tol*K and x[3]>v+tol*K and x[3]>x[0])
                came=(t[j-1][3]<v) if s<0 else (t[j-1][3]>v)   # approached from the right side
                if not (touched and came): continue
                used.add(v)
                ent=t[j+1][0];sl=(max(x[1],v)+5*K) if s<0 else (min(x[2],v)-5*K);R=(ent-sl)*s
                if R<8*K or R>60*K: continue
                tg=ent+s*rr*R;out=None
                for y in t[j+1:]:
                    if (s>0 and y[2]<=sl) or (s<0 and y[1]>=sl): out=-R;break
                    if (s>0 and y[1]>=tg) or (s<0 and y[2]<=tg): out=rr*R;break
                    if y[4]>=912: out=(y[3]-ent)*s;break
                if out is None: out=(t[-1][3]-ent)*s
                T.append(dict(D=D,em=t[j+1][4],xm=t[-1][4],v=out/K-COST,side=s));n+=1;break
    return T
for rr in (2,3):
    for wt in (None,'5d','hhhl'):
        T=zone_trades(rr=rr,with_trend=wt)
        if T: summ(T,f"zone rejection {rr}R trend={wt}")
