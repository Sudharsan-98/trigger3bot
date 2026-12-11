# Gap-up / gap-down strategy search. 3m data 2014-2026, 25k-scaled points, cost 5. Robust = + in both halves.
import json,collections,itertools
raw={}
for f,lo,hi in (('/home/claude/bt/d3.json','0','2023-01-01'),('/home/claude/bt/a3.json','2023-01-01','9')):
    for k,v in json.load(open(f)).items():
        if lo<=k<hi: raw[k]=v
DL=sorted(k for k in raw if len(raw[k])>=100)
DAYS=[]
for di in range(1,len(DL)):
    D=DL[di];p=raw[DL[di-1]];t=raw[D]
    pc=p[-1][3];o=t[0][0];g=(o-pc)/pc*100
    DAYS.append((D,t,pc,max(b[1] for b in p),min(b[2] for b in p),g))
def trade(t,i0,s,ent,sl,tg,K):
    R=(ent-sl)*s
    if R<8*K: return None
    for b in t[i0:]:
        if (s>0 and b[2]<=sl) or (s<0 and b[1]>=sl): return -R/K-5
        if tg is not None and ((s>0 and b[1]>=tg) or (s<0 and b[2]<=tg)): return (tg-ent)*s/K-5
        if b[4]>=912: return (b[3]-ent)*s/K-5
    return (t[-1][3]-ent)*s/K-5
def strat(gdir,gmin,gmax,orm,mode,slm,exitm):
    """gdir +1 gap up / -1 gap down; orm opening range minutes (15/30); mode 'fade' or 'go';
       trigger: first close beyond OR (opposite side for fade = toward the gap fill) before 12:00"""
    T=[]
    for D,t,pc,pdh,pdl,g in DAYS:
        if not (gmin<=g*gdir<gmax): continue
        K=t[0][0]/25000
        orb=[b for b in t if b[4]<555+orm];H=max(b[1] for b in orb);L=min(b[2] for b in orb)
        s=-gdir if mode=='fade' else gdir      # fade: trade toward previous close
        lv=H if s>0 else L
        for i,b in enumerate(t):
            if b[4]<555+orm: continue
            if b[4]>=720: break
            if (b[3]-lv)*s>0:
                if i+1>=len(t): break
                ent=t[i+1][0]
                sl={'or':(L if s>0 else H)-s*3*K,'mid':(H+L)/2,'cdl':(b[2] if s>0 else b[1])-s*3*K}[slm]
                R=(ent-sl)*s
                tg={'fill':pc if mode=='fade' else None,'2R':ent+s*2*R,'3R':ent+s*3*R,'hold':None}[exitm]
                if exitm=='fill' and mode!='fade': break
                if tg is not None and (tg-ent)*s<=0: break
                r=trade(t,i+1,s,ent,sl,tg,K)
                if r is not None: T.append((D,r))
                break
    return T
res=[]
for gdir,(gmin,gmax),orm,mode,slm,exitm in itertools.product((1,-1),((0.15,0.4),(0.4,0.8),(0.8,9),(0.15,9),(0.4,9)),(15,30),('fade','go'),('or','mid','cdl'),('fill','2R','3R','hold')):
    if exitm=='fill' and mode=='go': continue
    T=strat(gdir,gmin,gmax,orm,mode,slm,exitm)
    if len(T)<40: continue
    Y=collections.defaultdict(float)
    for D,v in T: Y[D[:4]]+=v
    a=sum(v for D,v in T if D<'2021');b=sum(v for D,v in T if D>='2021')
    res.append((min(a,b),f"{'UP ' if gdir>0 else 'DN '}{gmin}-{gmax}% OR{orm} {mode:4} SL={slm:3} X={exitm:4} | {len(T):4}tr win{sum(v>0 for _,v in T)/len(T):4.0%} avg{sum(v for _,v in T)/len(T):+5.1f} | 14-20 {a:+6.0f} | 21-26 {b:+6.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)}"))
res.sort(reverse=True)
print("TOTAL combos",len(res)," robust (both halves +):",sum(1 for r in res if r[0]>0))
for r in res[:25]: print(r[1])
