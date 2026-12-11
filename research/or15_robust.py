import json,collections,itertools
src=open('retest_family.py').read()
exec(src[:src.index("def report(")])
def retest2(t,K,H,L,t0,last_brk,buf=5,zone=10,wait=60,rr=3,maxR=60,cost=5,slip=0):
    bi=None
    for i,x in enumerate(t):
        if x[4]<t0: continue
        if x[4]>last_brk: break
        if x[3]>H: s=1;bi=i;break
        if x[3]<L: s=-1;bi=i;break
    if bi is None: return None
    lv=H if s>0 else L; sl=lv-s*buf*K; z=lv+s*zone*K; ent=None
    for j in range(bi+1,len(t)):
        x=t[j]
        if x[4]>=t[bi][4]+5+wait: break
        if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): return None
        if (s>0 and x[2]<=z) or (s<0 and x[1]>=z):
            ent=z if ((s>0 and x[0]>z) or (s<0 and x[0]<z)) else x[0]; st=j; break
    if ent is None: return None
    R=(ent-sl)*s
    if R<8*K or R>maxR*K: return None
    tg=ent+s*rr*R
    for j in range(st,len(t)):
        x=t[j]
        if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): return (s,-R/K-cost-slip)
        if j>st and ((s>0 and x[1]>=tg) or (s<0 and x[2]<=tg)): return (s,rr*R/K-cost)
        if x[4]>=912: return (s,(x[3]-ent)*s/K-cost)
    return (s,(t[-1][3]-ent)*s/K-cost)
def run(data,days_,**kw):
    T=[]
    for D in days_:
        t=data[D];x=[z for z in t if z[4]<570]
        if not x: continue
        r=retest2(t,t[0][0]/25000,max(z[1] for z in x),min(z[2] for z in x),570,kw.pop('last',630) if False else kw.get('last_',630),**{k:v for k,v in kw.items() if k!='last_'})
        if r: T.append((D,)+r)
    return T
def line(T):
    Y=collections.defaultdict(float)
    for D,s,v in T: Y[D[:4]]+=v
    a=sum(v for D,s,v in T if D<'2021');b=sum(v for D,s,v in T if D>='2021')
    return f"{len(T):4}tr avg{sum(v for *_,v in T)/max(1,len(T)):+5.1f} | 15-20 {a:+6.0f} 21-26 {b:+6.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)}"
DD=[D for D in DL if D>='2015']
print("BASE                     ",line(run(F,DD)))
print("--- sensitivity (one change at a time)")
for k,vals in (('buf',(3,8,10)),('zone',(5,15,20)),('wait',(30,45,90)),('rr',(2,2.5,4)),('maxR',(40,80)),('last_',(600,660,720))):
    for v in vals: print(f"{k}={v:<5}                ",line(run(F,DD,**{k:v})))
print("--- costs")
for c,sl in ((8,0),(5,3),(8,3)): print(f"cost {c} + SL slippage {sl}    ",line(run(F,DD,cost=c,slip=sl)))
T=run(F,DD)
print("--- CE vs PE  CE:",round(sum(v for _,s,v in T if s>0)),"PE:",round(sum(v for _,s,v in T if s<0)))
M=collections.defaultdict(float)
for D,s,v in T: M[D[:7]]+=v
print("months +",sum(v>0 for v in M.values()),"/",len(M)," worst month",round(min(M.values())))
s=0;w=0
for *_,v in T: s=s+1 if v<0 else 0; w=max(w,s)
print("max losing streak",w)
# Angel native 5m data 2023-26
a5=json.load(open('/home/claude/bt/a5.json'))
A={D:[b for b in v if 555<=b[4]<=925] for D,v in a5.items() if len(v)>=60 and D>='2023'}
TA=run(A,sorted(A));TF=run(F,[D for D in DD if D>='2023' and D in A])
print("--- 2023-26 Angel native 5m:",line(TA)," | same days 3m->5m:",line(TF))
print("--- FIRST CANDLE (already in bot) under same cost checks")
def fcrun(data,days_,**kw):
    T=[]
    for D in days_:
        t=data[D];f=t[0]
        if f[4]!=555: continue
        col=1 if f[3]>f[0] else -1
        # break must be 9:20/9:25 in colour direction
        b=None
        for x in t[1:3]:
            if x[3]>f[1]: b=1;break
            if x[3]<f[2]: b=-1;break
        if b is None or b!=col: continue
        r=retest2(t,f[0]/25000,f[1],f[2],560,565,wait=30,**kw)
        if r: T.append((D,)+r)
    return T
for c,sl in ((5,0),(8,0),(5,3),(8,3)): print(f"FC cost {c} slip {sl}:",line(fcrun(F,DD,cost=c,slip=sl)))
