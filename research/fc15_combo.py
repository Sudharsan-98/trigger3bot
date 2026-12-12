# FC15 short: filters (gap, weekday/expiry, regime, prev-day position) + 3-strategy combo (PDH + midday momentum + FC15 short)
import collections,pickle,datetime
src=open('research/lab_verify.py').read().split('print("== first candle')[0];exec(src)
RS=0.65*65
T=[]
for D in CTX:
    if CTX[D]['atr'] is None: continue
    e=fc_retest(D)
    if not e: continue
    r=sim(M1[D],e[0],e[1],e[2],None)
    if not r: continue
    x=CTX[D];o=M1[D][0][1];K=o/25000
    wd=datetime.date.fromisoformat(D).weekday()
    exp=(wd==3 and D<'2025-09-01') or (wd==1 and D>='2025-09-01')
    T.append(dict(D=D,v=r[0],gap=(o-x['pdc'])/K,reg=x['reg'],wd=wd,exp=exp,inpd=x['pdl']<o<x['pdh'],em=e[0]))
def line(nm,X):
    if len(X)<15: print(f"{nm:34} n{len(X)} (few)");return
    Y=collections.defaultdict(float)
    for t in X: Y[t['D'][:4]]+=t['v']
    gp=sum(t['v'] for t in X if t['v']>0);gl=-sum(t['v'] for t in X if t['v']<0)
    print(f"{nm:34} n{len(X):3} win{sum(t['v']>0 for t in X)/len(X):4.0%} PF{gp/max(gl,1):4.2f} avg{sum(t['v'] for t in X)/len(X):+6.1f} | "+' '.join(f"{y[2:]}:{v:+5.0f}" for y,v in sorted(Y.items())))
line("ALL",T); line("SKIP gap down <-30",[t for t in T if t["gap"]>=-30])
for nm,f in [("gap up >30",lambda t:t['gap']>30),("gap down <-30",lambda t:t['gap']<-30),("flat open |gap|<=30",lambda t:abs(t['gap'])<=30),
             ("open inside PD range",lambda t:t['inpd']),("open outside PD range",lambda t:not t['inpd']),
             ("regime up",lambda t:t['reg']=='up'),("regime down",lambda t:t['reg']=='down'),("regime range",lambda t:t['reg']=='range'),
             ("expiry day",lambda t:t['exp']),("not expiry",lambda t:not t['exp']),
             ("entry by 10:00",lambda t:t['em']<=600),("entry after 10:00",lambda t:t['em']>600)]+[(f"weekday {d}",(lambda d:lambda t:t['wd']==d)(d)) for d in range(5)]:
    line(nm,[t for t in T if f(t)])
# ---- 3-strategy combo
pmsrc=open('research/pm_recheck.py').read().split('RS=0.65*65')[0];exec(pmsrc)
pm={D:v*RS for D,v in run(80).items()}
fc={t['D']:t['v']*RS for t in T if t['gap']>=-30}
B=pickle.load(open('/tmp/bot_idx.pkl','rb'))['nifty']
bot=collections.defaultdict(float)
for t in B: bot[t['D']]+=t['rs']
def dd(s):
    eq=pk=d=0
    for v in s: eq+=v;pk=max(pk,eq);d=min(d,eq-pk)
    return d
S0='2023-10'
pm={D:v for D,v in pm.items() if D>=S0};fc={D:v for D,v in fc.items() if D>=S0}
days=sorted(set(pm)|set(fc)|set(bot))
for nm,parts in [("PDH",[bot]),("PDH+MID",[bot,pm]),("PDH+FC15",[bot,fc]),("PDH+MID+FC15",[bot,pm,fc])]:
    s=[sum(p.get(D,0) for p in parts) for D in days]
    M=collections.defaultdict(float)
    for D,v in zip(days,s): M[D[:7]]+=v
    Y=collections.defaultdict(float)
    for D,v in zip(days,s): Y[D[:4]]+=v
    print(f"{nm:14} Rs{sum(s):+10,.0f} DD Rs{dd(s):,.0f} months+ {sum(v>0 for v in M.values())}/{len(M)} worst Rs{min(M.values()):,.0f} | "+' '.join(f"{y}:{v/1000:+.0f}k" for y,v in sorted(Y.items())))
both=[D for D in fc if D in pm];print("FC & MID same day:",len(both))
