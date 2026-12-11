# Gap-up above PDH -> dips 30-100 below PDH -> 5m close back above PDH -> CE.  Mirror gap-down/PDL -> PE.  Angel 5m 2023-2026, 25k pts, cost 5.
import gzip,csv,collections
rows=list(csv.reader(gzip.open('/home/claude/trigger3bot/data/nifty5m.csv.gz','rt')))[1:]
F=collections.defaultdict(list)
for d,m,o,h,l,c in rows:
    if d>='2022-12-01' and 555<=int(m)<=925: F[d].append((float(o),float(h),float(l),float(c),int(m)))
DL=sorted(D for D in F if len(F[D])>=60)
def run(side,gapmin=50,dmin=30,dmax=100,slm='dip',rr=3,last=780,tgt='rr'):
    T=[]
    for di in range(1,len(DL)):
        D=DL[di]
        if D<'2023-01-01': continue
        p=F[DL[di-1]];t=F[D];K=t[0][0]/25000
        lv=max(x[1] for x in p) if side>0 else min(x[2] for x in p)
        o=t[0][0]
        if (o-lv)*side<gapmin*K: continue
        P=[(x[0]*side,(x[1] if side>0 else x[2])*side,(x[2] if side>0 else x[1])*side,x[3]*side,x[4]) for x in t]; L=lv*side; O=o*side
        dip=None;bel=False
        for i,x in enumerate(P[:-1]):
            if x[4]>last: break
            if x[2]<L: bel=True; dip=x[2] if dip is None else min(dip,x[2])
            if bel and x[3]>L:
                depth=(L-dip)/K
                if depth>dmax: break
                if depth<dmin: bel=False; continue
                ent=P[i+1][0]
                sl={'dip':dip-5*K,'cdl':x[2]-5*K,'lv':L-15*K}[slm];R=ent-sl
                if R<10*K or R>90*K: break
                tg=O if tgt=='gap' else ent+rr*R
                if tg<=ent: tg=ent+rr*R
                out=None
                for y in P[i+1:]:
                    if y[2]<=sl: out=-R;break
                    if tgt!='hold' and y[1]>=tg: out=tg-ent;break
                    if y[4]>=912: out=y[3]-ent;break
                if out is None: out=P[-1][3]-ent
                T.append((D,out/K-5));break
    return T
def show(name,T):
    Y=collections.defaultdict(float);M=collections.defaultdict(float)
    for D,v in T: Y[D[:4]]+=v;M[D[:7]]+=v
    print(f"{name:46} {len(T):3}tr win{sum(v>0 for _,v in T)/max(1,len(T)):4.0%} avg{sum(v for _,v in T)/max(1,len(T)):+6.1f} total{sum(Y.values()):+6.0f} | "+' '.join(f"{y[2:]}:{v:+.0f}" for y,v in sorted(Y.items()))+f" | +mo {sum(v>0 for v in M.values())}/{len(M)}")
for side,nm in ((1,'GAP-UP PDH dip->reclaim CE'),(-1,'GAP-DN PDL pop->lose PE')):
    for slm in ('dip','cdl','lv'):
        for tgt,rr in (('rr',2),('rr',3),('gap',3),('hold',3)):
            show(f"{nm} SL={slm} TG={tgt}{rr if tgt=='rr' else ''}",run(side,slm=slm,rr=rr,tgt=tgt))
    show(f"{nm} depth 10-100, SL dip 3R",run(side,dmin=10))
    show(f"{nm} gap>=100, SL dip 3R",run(side,gapmin=100))
