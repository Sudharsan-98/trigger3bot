# Bot (current pdh_engine FINAL) + idea A (1hr range break, SL mid, hold to 15:15) on the same 12 years.
import json,sys,collections
sys.path.insert(0,'/home/claude/trigger3bot'); import pdh_engine as E
raw={}
for f,lo,hi in (('/home/claude/bt/d3.json','0','2023-01-01'),('/home/claude/bt/a3.json','2023-01-01','9')):
    for k,v in json.load(open(f)).items():
        if lo<=k<hi: raw[k]=v
days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in raw.items()}
DL=sorted(k for k in days if len(days[k])>=100)
COST=E.COST_PTS
# ---- bot
BOT=[]
months=sorted({d[:7] for d in DL})
for m in months:
    if DL.index(next(x for x in DL if x.startswith(m)))<270: continue   # need 12+ months history for adaptive rule
    tr,_,_=E.run_month(days,DL,m)
    for t in tr:
        if t.get('open'): continue
        BOT.append(dict(D=t['D'],em=t['em'],xm=t['xm'],v=(t['pts']/t['k']-2*COST)/2*t.get('lots',1),nm=t['nm']))
start=BOT[0]['D'][:7]
# ---- idea A on 5m built from 3m
def five(b):
    g=collections.OrderedDict()
    for x in b:
        k=555+((x['m']-555)//5)*5
        if k in g: y=g[k];y[1]=max(y[1],x['h']);y[2]=min(y[2],x['l']);y[3]=x['c']
        else: g[k]=[x['o'],x['h'],x['l'],x['c'],k]
    return list(g.values())
A=[]
for D in DL:
    if D[:7]<start: continue
    t=[b for b in five(days[D]) if b[4]<=925];K=25000/t[0][0]
    f=[b for b in t if b[4]<615];hh=max(b[1] for b in f);hl=min(b[2] for b in f);mid=(hh+hl)/2
    for i,b in enumerate(t):
        if b[4]<615 or b[4]>840 or i+1>=len(t): continue
        s=1 if b[3]>hh else -1 if b[3]<hl else 0
        if not s: continue
        ent=t[i+1][0];out=None;xm=t[-1][4]
        for j in range(i+1,len(t)):
            x=t[j]
            if (s>0 and x[2]<=mid) or (s<0 and x[1]>=mid): out=-abs(ent-mid);xm=x[4];break
            if x[4]>=915: out=(x[3]-ent)*s;xm=x[4];break
        if out is None: out=(t[-1][3]-ent)*s
        A.append(dict(D=D,em=t[i+1][4],xm=xm,v=out*K-COST,nm='1hrA'));break
def summ(T,name):
    Y=collections.defaultdict(float);M=collections.defaultdict(float);eq=pk=dd=0
    for t in sorted(T,key=lambda t:(t['D'],t['em'])):
        Y[t['D'][:4]]+=t['v'];M[t['D'][:7]]+=t['v'];eq+=t['v'];pk=max(pk,eq);dd=min(dd,eq-pk)
    worstM=min(M.values())
    print(f"{name:34} {len(T):5}tr total {sum(Y.values()):+7.0f}  maxDD {dd:+6.0f}  worst month {worstM:+5.0f}  +months {sum(v>0 for v in M.values())}/{len(M)}  +years {sum(v>0 for v in Y.values())}/{len(Y)}")
    print("   "+' '.join(f"{y[2:]}:{v:+.0f}" for y,v in sorted(Y.items())))
    return Y
botD={t['D'] for t in BOT}
def overlap(a):
    return any(b['D']==a['D'] and not (a['xm']<=b['em'] or a['em']>=b['xm']) for b in BOT)
print("from",start,"to",DL[-1])
summ(BOT,"Bot only (current)")
summ(A,"1hr breakout only")
summ(BOT+A,"Both (all trades)")
summ(BOT+[a for a in A if not overlap(a)],"Both, 1hr only if no bot trade open")
summ(BOT+[a for a in A if a['D'] not in botD],"Both, 1hr only on no-bot days")
