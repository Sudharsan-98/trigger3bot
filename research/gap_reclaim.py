# Gap-down below PDL, later 15m close back above PDL -> CE.  Mirror: gap-up above PDH, 15m close back below PDH -> PE.
import json,collections
raw={}
for f,lo,hi in (('/home/claude/bt/d3.json','0','2023-01-01'),('/home/claude/bt/a3.json','2023-01-01','9')):
    for k,v in json.load(open(f)).items():
        if lo<=k<hi: raw[k]=v
DL=sorted(k for k in raw if len(raw[k])>=100)
def agg15(b):
    g=collections.OrderedDict()
    for o,h,l,c,m in b:
        k=555+(m-555)//15*15
        if k in g: x=g[k];x[1]=max(x[1],h);x[2]=min(x[2],l);x[3]=c
        else: g[k]=[o,h,l,c,k]
    return list(g.values())
def run(side_mode,sl_mode,tg_mode,last=780,gapmin=0):
    T=[]
    for di in range(1,len(DL)):
        D=DL[di];p=raw[DL[di-1]];t=raw[D];K=25000/t[0][0]
        pdh=max(b[1] for b in p);pdl=min(b[2] for b in p);o=t[0][0]
        if side_mode=='CE' and not (o<pdl-gapmin*K): continue
        if side_mode=='PE' and not (o>pdh+gapmin*K): continue
        s=1 if side_mode=='CE' else -1; lv=pdl if s>0 else pdh
        q=agg15(t);sig=None
        for i,x in enumerate(q):
            if x[4]+15>last: break
            if (x[3]-lv)*s>0: sig=i;break
        if sig is None: continue
        x=q[sig]; em=x[4]+15
        bars=[b for b in t if b[4]>=em]
        if not bars: continue
        ent=bars[0][0]
        lowday=min(b[2] for b in t if b[4]<em) if s>0 else max(b[1] for b in t if b[4]<em)
        sl={'candle':x[2]-5*K if s>0 else x[1]+5*K,'level':lv-15*K if s>0 else lv+15*K,'day':lowday}[sl_mode]
        R=(ent-sl)*s
        if R<10*K: R=10*K;sl=ent-s*R
        tg=None if tg_mode=='hold' else ent+s*tg_mode*R
        out=None
        for b in bars:
            if (s>0 and b[2]<=sl) or (s<0 and b[1]>=sl): out=-R;break
            if tg and ((s>0 and b[1]>=tg) or (s<0 and b[2]<=tg)): out=tg_mode*R;break
            if b[4]>=912: out=(b[3]-ent)*s;break
        if out is None: out=(bars[-1][3]-ent)*s
        T.append((D,out/K-5,R/K))
    return T
def summ(T):
    Y=collections.defaultdict(float)
    for D,v,_ in T: Y[D[:4]]+=v
    w=sum(v>0 for _,v,_ in T)
    return f"{len(T):3}tr win{w/max(1,len(T)):4.0%} tot{sum(Y.values()):+6.0f} avgR{sum(r for *_,r in T)/max(1,len(T)):4.0f} +yrs {sum(v>0 for v in Y.values())}/{len(Y)} | "+' '.join(f"{y[2:]}:{v:+.0f}" for y,v in sorted(Y.items()))
for side in ('CE','PE'):
    for slm in ('candle','level','day'):
        for tg in (2,3,'hold'):
            print(f"{side} SL={slm:6} TG={str(tg):4}: "+summ(run(side,slm,tg)))
