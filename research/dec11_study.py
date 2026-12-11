# Dec-11 type: midday tight range then breakout; gap-down day new day-high after 12:00.  2015-2026, 3m->5m, 25k pts, cost 5.
import json,collections
exec(open('retest_family.py').read().split("def retest(")[0])   # raw, DL, F (5m), DAYH
def sim(t,i,s,sl,tg,K):
    ent=t[i+1][0];R=(ent-sl)*s
    if R<8*K: return None
    tgp=ent+s*tg*R if tg else None
    for x in t[i+1:]:
        if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): return -R/K-5
        if tgp and ((s>0 and x[1]>=tgp) or (s<0 and x[2]<=tgp)): return tg*R/K-5
        if x[4]>=912: return (x[3]-ent)*s/K-5
    return (t[-1][3]-ent)*s/K-5
def r1(di,D,maxw=0.35,tg=None,slm='mid',maxR=80):
    t=F[D];K=t[0][0]/25000
    rg=[x for x in t if 630<=x[4]<720]
    if len(rg)<10: return None
    H=max(x[1] for x in rg);L=min(x[2] for x in rg)
    if (H-L)/t[0][0]*100>maxw: return None
    for i,x in enumerate(t[:-1]):
        if x[4]<720: continue
        if x[4]>810: break
        s=1 if x[3]>H else -1 if x[3]<L else 0
        if not s: continue
        sl=(H+L)/2 if slm=='mid' else (L if s>0 else H)-s*3*K
        if (t[i+1][0]-sl)*s>maxR*K: return None
        return sim(t,i,s,sl,tg,K)
def r2(di,D,tg=None,maxR=90):
    t=F[D];K=t[0][0]/25000;pdh,pdl=DAYH[DL[di-1]][:2];o=t[0][0]
    if o<pdl: s=1
    elif o>pdh: s=-1
    else: return None
    for i,x in enumerate(t[:-1]):
        if x[4]<720: continue
        if x[4]>810: break
        prev=t[:i]
        ext=max(y[1] for y in prev) if s>0 else min(y[2] for y in prev)
        if (x[3]-ext)*s>0 and (x[3]-(pdl if s>0 else pdh))*s>0:
            sl=(pdl-5*K) if s>0 else (pdh+5*K)
            if (t[i+1][0]-sl)*s>maxR*K: return None
            return sim(t,i,s,sl,tg,K)
    return None
def report(name,fn):
    T=[]
    for di in range(8,len(DL)):
        D=DL[di];r=fn(di,D)
        if r is not None: T.append((D,r))
    if not T: print(name,'none');return
    Y=collections.defaultdict(float)
    for D,v in T: Y[D[:4]]+=v
    a=sum(v for D,v in T if D<'2021');b=sum(v for D,v in T if D>='2021');rc=sum(v for D,v in T if D>='2023')
    print(f"{name:48} {len(T):4}tr win{sum(v>0 for _,v in T)/len(T):4.0%} avg{sum(v for _,v in T)/len(T):+5.1f} | 15-20 {a:+6.0f} | 21-26 {b:+6.0f} | 23-26 {rc:+6.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)}")
for w in (0.25,0.35,0.5):
    for tg in (None,2,3):
        for slm in ('mid','other'):
            report(f"R1 midday range<{w}% break 12-13:30 SL {slm} X {tg or 'hold'}",lambda di,D:r1(di,D,w,tg,slm))
for tg in (None,2,3):
    report(f"R2 gap day new day-extreme after 12 (beyond PDL/PDH) X {tg or 'hold'}",lambda di,D:r2(di,D,tg))
# what did each rule do on 2026-12-11 (data in F from a3 ends 12-09; use nifty5m for today)
