# Afternoon momentum: at time T, if NIFTY moved > X in last 60 min, trade same direction. 3m data 2015-2026, 25k pts, cost 5.
import json,collections
exec(open('time_drift.py').read().split("W=[")[0])
def run(T0,X,sl_mode,exit_mode,sides=(1,-1),maxR=70):
    out=[]
    for di in range(1,len(DL)):
        D=DL[di];t=raw[D];K=t[0][0]/25000
        s0=px(t,T0);s1=px(t,T0-60);mv=(s0-s1)/K
        if abs(mv)<X: continue
        s=1 if mv>0 else -1
        if s not in sides: continue
        last=[x for x in t if T0-60<=x[4]<T0]
        nxt=[x for x in t if x[4]>=T0]
        if not nxt: continue
        ent=nxt[0][0]
        if sl_mode=='half': sl=ent-s*abs(s0-s1)/2
        elif sl_mode=='hourlo': sl=(min(x[2] for x in last) if s>0 else max(x[1] for x in last))
        else: sl=ent-s*sl_mode*K
        R=(ent-sl)*s
        if R<10*K or R>maxR*K: continue
        end=T0+60 if exit_mode=='1h' else 912
        tg=ent+s*2*R if exit_mode=='2R' else None
        if exit_mode=='2R': end=912
        r=None
        for x in nxt:
            if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): r=-R;break
            if tg and ((s>0 and x[1]>=tg) or (s<0 and x[2]<=tg)): r=2*R;break
            if x[4]>=end: r=(x[3]-ent)*s;break
        if r is None: r=(t[-1][3]-ent)*s
        out.append((D,s,r/K-5))
    return out
def show(name,T):
    if len(T)<30: return
    Y=collections.defaultdict(float)
    for D,s,v in T: Y[D[:4]]+=v
    a=sum(v for D,s,v in T if D<'2023');b=sum(v for D,s,v in T if D>='2023')
    ce=sum(v for D,s,v in T if s>0);pe=sum(v for D,s,v in T if s<0)
    print(f"{name:40} {len(T):4}tr win{sum(v>0 for *_,v in T)/len(T):4.0%} avg{sum(v for *_,v in T)/len(T):+5.1f} | 15-22 {a:+6.0f} | 23-26 {b:+6.0f} | CE {ce:+6.0f} PE {pe:+6.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)}")
for T0 in (720,780,840):
    for X in (40,60,80):
        for slm in ('half','hourlo',25):
            for ex in ('1h','eod','2R'):
                show(f"{T0//60}:{T0%60:02d} mv>{X} SL={slm} X={ex}",run(T0,X,slm,ex))
