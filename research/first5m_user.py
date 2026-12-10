# User's way: first 5m candle H/L break; SL just beyond the broken level (+buf); target RR x risk; exit 15:15.
import json,collections,sys
def load5(f,lo,hi,resample):
    src=json.load(open(f));d={}
    for D,bars in src.items():
        if not (lo<=D<hi): continue
        if not resample: d[D]=bars;continue
        g=collections.OrderedDict()
        for o,h,l,c,m in bars:
            k=555+((m-555)//5)*5
            if k in g: x=g[k];x[1]=max(x[1],h);x[2]=min(x[2],l);x[3]=c
            else: g[k]=[o,h,l,c,k]
        d[D]=list(g.values())
    return d
def run(d,buf=5,rr=3,last=660,retest=False,quick=False,colour=False,minR=10,maxR=60):
    days=[k for k in sorted(d) if len(d[k])>=60];T=[]
    for D in days:
        t=[b for b in d[D] if 555<=b[4]<=925];K=25000/t[0][0]
        f=t[0];H,L=f[1],f[2];col=1 if f[3]>f[0] else -1
        bi=None
        for i in range(1,len(t)):
            if t[i][4]>last:break
            if t[i][3]>H: s=1;bi=i;break
            if t[i][3]<L: s=-1;bi=i;break
        if bi is None: continue
        if quick and t[bi][4]>565: continue
        if colour and col!=s: continue
        lv=H if s>0 else L; sl=lv-buf/K if s>0 else lv+buf/K
        st=bi+1; ent=None
        if retest:
            for j in range(bi+1,min(bi+7,len(t))):
                x=t[j]
                if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): break
                if (s>0 and x[2]<=lv+10/K) or (s<0 and x[1]>=lv-10/K): ent=lv+10/K*s if (s>0 and x[0]>lv+10/K) or (s<0 and x[0]<lv-10/K) else x[0];st=j;break
            if ent is None: continue
        else:
            if bi+1>=len(t): continue
            ent=t[bi+1][0]
        risk=(ent-sl)*s
        if risk*K<minR or risk*K>maxR: continue
        out=None
        for j in range(st,len(t)):
            x=t[j]
            if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): out=-risk;break
            if j>st and ((s>0 and x[1]>=ent+rr*risk) or (s<0 and x[2]<=ent-rr*risk)): out=rr*risk;break
            if x[4]>=915: out=(x[3]-ent)*s;break
        if out is None: out=(t[-1][3]-ent)*s
        T.append((D,out*K-4))
    return T
def summ(T):
    Y=collections.defaultdict(float)
    for D,v in T: Y[D[:4]]+=v
    w=sum(v>0 for _,v in T)
    return f"{len(T):4}tr win{w/max(1,len(T)):4.0%} tot{sum(Y.values()):+6.0f} +yrs {sum(v>0 for v in Y.values())}/{len(Y)}"
NEW=load5('/home/claude/bt/a5.json','2023-01-01','9',False)
OLD=load5('/home/claude/bt/d3.json','2015-01-01','2023-01-01',True)
DEC={k:v for k,v in NEW.items() if k>='2026-12-01'}

import collections as C2
for name,kw in [("RETEST 3R",dict(retest=True)),("RETEST 2R",dict(retest=True,rr=2)),("RETEST 3R quick+colour",dict(retest=True,quick=True,colour=True)),("RETEST 2R quick+colour",dict(retest=True,rr=2,quick=True,colour=True)),("RETEST 3R buf10",dict(retest=True,buf=10)),("RETEST 3R last 10:15",dict(retest=True,last=615))]:
    print(f"{name:26} Dec26: {summ(run(DEC,**kw))} | 2023-26: {summ(run(NEW,**kw))} | 2015-22: {summ(run(OLD,**kw))}")
T=run(NEW,retest=True,quick=True,colour=True)
M=C2.defaultdict(float)
for D,v in T: M[D[:7]]+=v
print("months+",sum(v>0 for v in M.values()),"/",len(M)," worst month",round(min(M.values())))
for D,v in T:
    if D>='2026-10-01': print(" ",D,round(v))
