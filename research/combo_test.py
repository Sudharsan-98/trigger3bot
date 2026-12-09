import json,sys,collections,pandas as pd
sys.path.insert(0,'/tmp'); import engk as E
src=open('/tmp/gap.py').read(); exec(src[:src.index("A=load('/home")])
BD=pd.read_pickle('/tmp/bigday.pkl').set_index('D')
REG={'rejH','brkUp','bncH','bncL'}; CORE={'rejFC','srRej'}
def loadE(f):
    d=json.load(open(f)); days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in d.items()}
    return days, sorted(x for x in days if len(days[x])>=100)
M=[]  # per month: dict(m, full=[(D,em,xm,v,nm)], core=[...], gap=[...])
GP=dict(ov=0,last=780,sl='mid',maxR=150,rr=3,be=0)
for f,a,b in [('/home/claude/bt/d3.json','2015-03','2022-12'),('/home/claude/bt/a3.json','2023-01','2026-12')]:
    days,DL=loadE(f); g=gap(*load(f),a+'-01',b+'-31',GP)
    for m in sorted({x[:7] for x in DL if a<=x[:7]<=b}):
        if DL.index(next(x for x in DL if x.startswith(m)))<21: continue
        E.MONTH_STOP=-1e9
        out={}
        for nm,keep in (('full',CORE|REG),('core',CORE)):
            E.KEEP=keep; tr,_,_=E.run_month(days,DL,m)
            out[nm]=[(t['D'],t['em'],t['xm'],(t['pts']/t['k']-10)/2,t['nm']) for t in tr]
        gg=g[g.D.str.startswith(m)] if len(g) else g
        out['gap']=[(r.D,r.em,r.xm,r.v,'gapPE') for r in gg.itertuples()]
        out['m']=m; M.append(out)
def run(adapt,usegap,aplus,stop=-250):
    Y=collections.Counter();eq=pk=dd=0
    for i,mo in enumerate(M):
        regp=sum(v for x in M[max(0,i-12):i] for (_,_,_,v,nm) in x['full'] if nm in REG)
        tr=mo['full'] if (not adapt or (i>=12 and regp>0)) else mo['core']
        tr=list(tr)
        if usegap:
            for gt in mo['gap']:
                if not any(t[0]==gt[0] and not (gt[2]<=t[1] or gt[1]>=t[2]) for t in tr): tr.append(gt)
        tr.sort(key=lambda t:(t[0],t[1]))
        c1=0;cw=0
        for D,em,xm,v,nm in tr:
            if c1<=stop: break
            lots=2 if (aplus and D in BD.index and (BD.at[D,'f15rel']>0.6 or BD.at[D,'gapout']==-1)) else 1
            c1+=v; cw+=v*lots
        Y[mo['m'][:4]]+=cw; eq+=cw; pk=max(pk,eq); dd=min(dd,eq-pk)
    old=sum(v for k,v in Y.items() if k<'2023');new=sum(v for k,v in Y.items() if k>='2023')
    return f"tot {round(old+new):5} old {round(old):5} new {round(new):5} ddM {round(dd):5} pos {sum(v>0 for v in Y.values())}/12 | "+' '.join(f"{k[2:]}:{round(v)}" for k,v in sorted(Y.items()))
for lab,a,g,p in [('NOW (bot)',0,0,0),('+adaptive',1,0,0),('+gapPE',0,1,0),('+A+ 2lots',0,0,1),('adaptive+gap',1,1,0),('ALL THREE',1,1,1)]:
    print(f"{lab:14}",run(a,g,p),flush=True)
