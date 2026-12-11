exec(open('gap_strats.py').read().split("res=[]")[0])
# best gap-down rows
import itertools
rows=[]
for (gmin,gmax),orm,mode,slm,exitm in itertools.product(((0.15,0.4),(0.4,0.8),(0.8,9),(0.15,9),(0.4,9)),(15,30),('fade','go'),('or','mid','cdl'),('fill','2R','3R','hold')):
    if exitm=='fill' and mode=='go': continue
    T=strat(-1,gmin,gmax,orm,mode,slm,exitm)
    if len(T)<40: continue
    a=sum(v for D,v in T if D<'2021');b=sum(v for D,v in T if D>='2021')
    rows.append((min(a,b),f"DN {gmin}-{gmax}% OR{orm} {mode} SL={slm} X={exitm} | {len(T)}tr avg{sum(v for _,v in T)/len(T):+.1f} | 14-20 {a:+.0f} | 21-26 {b:+.0f}"))
rows.sort(reverse=True); print("gap-down robust:",sum(r[0]>0 for r in rows),"/",len(rows))
for r in rows[:6]: print(r[1])
# FIRST break either side of 15m OR, SL = OR other side (or mid), hold
def either(gdir,gmin,gmax,orm,slm,exitm='hold'):
    T=[]
    for D,t,pc,pdh,pdl,g in DAYS:
        if not (gmin<=g*gdir<gmax): continue
        K=t[0][0]/25000
        orb=[b for b in t if b[4]<555+orm];H=max(b[1] for b in orb);L=min(b[2] for b in orb)
        for i,b in enumerate(t):
            if b[4]<555+orm: continue
            if b[4]>=720 or i+1>=len(t): break
            s=1 if b[3]>H else -1 if b[3]<L else 0
            if not s: continue
            ent=t[i+1][0]; sl=(H+L)/2 if slm=='mid' else (L if s>0 else H)-s*3*K
            R=(ent-sl)*s; tg=None if exitm=='hold' else ent+s*exitm*R
            r=trade(t,i+1,s,ent,sl,tg,K)
            if r is not None: T.append((D,r,s))
            break
    return T
for gdir in (1,-1):
  for gm in ((0.15,9),(0.3,9),(0.4,9),(0.4,0.8)):
    for slm in ('or','mid'):
      for ex in ('hold',3):
        T=either(gdir,gm[0],gm[1],15,slm,ex)
        Y=collections.defaultdict(float)
        for D,v,_ in T: Y[D[:4]]+=v
        a=sum(v for D,v,_ in T if D<'2021');b=sum(v for D,v,_ in T if D>='2021')
        ce=sum(v for _,v,s in T if s>0);pe=sum(v for _,v,s in T if s<0)
        print(f"EITHER {'UP' if gdir>0 else 'DN'} {gm} SL={slm} X={ex}: {len(T)}tr win{sum(v>0 for _,v,_ in T)/len(T):.0%} avg{sum(v for _,v,_ in T)/len(T):+.1f} | 14-20 {a:+.0f} 21-26 {b:+.0f} | CE {ce:+.0f} PE {pe:+.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)} | 23:{Y['2023']:+.0f} 24:{Y['2024']:+.0f} 25:{Y['2025']:+.0f} 26:{Y['2026']:+.0f}")
