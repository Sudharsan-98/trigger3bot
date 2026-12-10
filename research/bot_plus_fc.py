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

def fc_trades(rr=3,quick=True,colour=True,buf=5):
    A=[]
    for D in DL:
        if D[:7]<start: continue
        t=[b for b in five(days[D]) if b[4]<=925];K=25000/t[0][0]
        f=t[0];H,L=f[1],f[2];col=1 if f[3]>f[0] else -1;bi=None
        for i in range(1,len(t)):
            if t[i][4]>660:break
            if t[i][3]>H: s=1;bi=i;break
            if t[i][3]<L: s=-1;bi=i;break
        if bi is None or (quick and t[bi][4]>565) or (colour and col!=s): continue
        lv=H if s>0 else L; sl=lv-buf/K*s; ent=None
        for j in range(bi+1,min(bi+7,len(t))):
            x=t[j]
            if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): break
            if (s>0 and x[2]<=lv+10/K) or (s<0 and x[1]>=lv-10/K):
                z=lv+10/K*s; ent=z if (s>0 and x[0]>z) or (s<0 and x[0]<z) else x[0]; st=j;break
        if ent is None: continue
        risk=(ent-sl)*s
        if risk*K<10 or risk*K>60: continue
        out=None;xm=t[-1][4]
        for j in range(st,len(t)):
            x=t[j]
            if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): out=-risk;xm=x[4];break
            if j>st and ((s>0 and x[1]>=ent+rr*risk) or (s<0 and x[2]<=ent-rr*risk)): out=rr*risk;xm=x[4];break
            if x[4]>=915: out=(x[3]-ent)*s;xm=x[4];break
        if out is None: out=(t[-1][3]-ent)*s
        A.append(dict(D=D,em=t[st][4],xm=xm,v=out*K-COST,nm='FC5',side=s))
    return A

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
FC=fc_trades()
BS={}
for t in BOT: BS.setdefault(t['D'],[]).append(t)
same=sum(1 for a in FC if any(b['nm']=='rejFC' for b in BS.get(a['D'],[])) and a['side']<0)
ovl=sum(1 for a in FC if overlap(a))
print(f"FC5 trades {len(FC)} | same day as bot rejFC (PE) {same} | time-overlap with any bot trade {ovl}")
summ(BOT,"Bot only (current)")
summ(FC,"First-candle retest only")
summ(BOT+FC,"Bot + FC (all)")
summ(BOT+[a for a in FC if not overlap(a)],"Bot + FC only if no bot trade open")
FC2=fc_trades(quick=False,colour=False)
summ(FC2,"FC retest (no quick/colour) only")
summ(BOT+[a for a in FC2 if not overlap(a)],"Bot + FC(no filter), no overlap")
