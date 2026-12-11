# Realistic overnight carry: decide & enter at 15:12 using only data up to 15:12; exit next day 9:20 (close of 9:18 bar).
import json,collections
raw={}
for f,lo,hi in (('/home/claude/bt/d3.json','0','2023-01-01'),('/home/claude/bt/a3.json','2023-01-01','9')):
    for k,v in json.load(open(f)).items():
        if lo<=k<hi: raw[k]=v
DL=sorted(k for k in raw if len(raw[k])>=100)
COST,THETA=5,8
def snap(D):
    b=[x for x in raw[D] if x[4]<=909]          # bars that closed by 15:12
    return dict(px=b[-1][3],h=max(x[1] for x in b),l=min(x[2] for x in b),o=raw[D][0][0])
def exitpx(D):
    b=[x for x in raw[D] if x[4]<=558]           # 9:18 bar closes 9:21
    return b[-1][3] if b else raw[D][0][0]
def run(side,cond):
    T=[]
    for i in range(6,len(DL)-1):
        D=DL[i];s=snap(D);pos=(s['px']-s['l'])/max(1e-9,s['h']-s['l'])
        if not cond(pos,i,s): continue
        K=s['px']/25000
        v=(exitpx(DL[i+1])-s['px'])*side/K-COST-THETA
        T.append((D,v))
    return T
cl={D:raw[D][-1][3] for D in DL}
CE=run(1,lambda pos,i,s:pos>=0.75)
PE=run(-1,lambda pos,i,s:pos<=0.25)
CE5=run(1,lambda pos,i,s:pos>=0.75 and s['px']>cl[DL[i-5]])
PE5=run(-1,lambda pos,i,s:pos<=0.25 and s['px']<cl[DL[i-5]])
def months(T):
    M=collections.OrderedDict()
    for D,v in T:
        if D>='2023-01': M.setdefault(D[:7],[]).append(v)
    return M
Ms=[months(x) for x in (CE,PE,CE5,PE5)]
allm=sorted(set().union(*[m.keys() for m in Ms]))
print("month   | CE(top25%)     | PE(bottom25%)  | CE+5d up      | PE+5d down")
tot=[0,0,0,0];pos=[0,0,0,0]
for mo in allm:
    row=[]
    for k,m in enumerate(Ms):
        v=m.get(mo,[]);s=sum(v);tot[k]+=s;pos[k]+=s>0
        row.append(f"{len(v):2}tr {s:+6.0f}")
    print(mo," | ".join(row))
print("TOTAL  ",tot," +months",pos,"of",len(allm))
for name,T in (("CE",CE),("PE",PE),("CE5",CE5),("PE5",PE5)):
    Y=collections.defaultdict(float)
    for D,v in T: Y[D[:4]]+=v
    print(name,' '.join(f"{y}:{v:+.0f}" for y,v in sorted(Y.items())))
