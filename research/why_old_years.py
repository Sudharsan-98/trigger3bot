import json,sys,collections,pandas as pd,numpy as np
sys.path.insert(0,'/home/claude/trigger3bot'); import pdh_engine as E
def load(f):
    d=json.load(open(f)); days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in d.items()}
    return days, sorted(x for x in days if len(days[x])>=100)
rows=[]
for tag,f,a,b in [('old','/home/claude/bt/d3.json','2015-03','2022-12'),('new','/home/claude/bt/a3.json','2023-01','2026-12')]:
    days,DL=load(f)
    for m in sorted({x[:7] for x in DL if a<=x[:7]<=b}):
        if DL.index(next(x for x in DL if x.startswith(m)))<21: continue
        tr,c,st=E.run_month(days,DL,m)
        for t in tr:
            i=DL.index(t['D'])
            rg=lambda d:(max(x['h'] for x in days[d])-min(x['l'] for x in days[d]))/days[d][0]['o']*100
            atr=np.mean([rg(x) for x in DL[i-5:i]]); atr20=np.mean([rg(x) for x in DL[i-20:i]])
            c20=[days[x][-1]['c'] for x in DL[i-20:i]]; c60=[days[x][-1]['c'] for x in DL[max(0,i-60):i]]
            mom=(days[DL[i-1]][-1]['c']/c20[0]-1)*100
            rows.append(dict(tag=tag,D=t['D'],y=t['D'][:4],nm=t['nm'],side=t['side'],v=(t['pts']/t['k']-10)/2,R=t['R']/t['k'],em=t['em'],up=t['up'],atr=atr,atr20=atr20,mom=mom,why=t['why']))
df=pd.DataFrame(rows); df.to_pickle('/tmp/why.pkl')
def g(col):
    x=df.groupby(['tag',col],observed=True).v.agg(['count','mean','sum']).round(1).unstack(0); print('\n#',col); print(x.to_string())
g('nm'); g('side'); g('y')
df['atrb']=pd.cut(df.atr,[0,0.6,0.8,1.0,1.3,9]); g('atrb')
df['momb']=pd.cut(df.mom,[-50,-4,-1.5,0,1.5,4,50]); g('momb')
df['Rb']=pd.cut(df.R,[0,40,50,60,80,120]); g('Rb')
df['tb']=pd.cut(df.em,[0,600,660,720,780,880]); g('tb')
g('why')
