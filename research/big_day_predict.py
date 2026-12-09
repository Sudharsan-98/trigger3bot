import json,numpy as np,pandas as pd
rows=[]
for tag,f in [('old','/home/claude/bt/d3.json'),('new','/home/claude/bt/a3.json')]:
    d=json.load(open(f)); days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v if m<=927] for k,v in d.items()}
    DL=sorted(x for x in days if len(days[x])>=100)
    rng=lambda b:max(x['h'] for x in b)-min(x['l'] for x in b)
    for i,dd in enumerate(DL):
        if i<21: continue
        if tag=='old' and dd>='2023-01-01': continue
        if tag=='new' and dd<'2023-01-01': continue
        b=days[dd];p=days[DL[i-1]];k=b[0]['o']/25000
        f15=[x for x in b if x['m']<570];rest=[x for x in b if x['m']>=570]
        prevR=[rng(days[x])/days[x][0]['o']*100 for x in DL[i-20:i]]
        PH=max(x['h'] for x in p);PL=min(x['l'] for x in p);PC=p[-1]['c']
        o=b[0]['o']
        rows.append(dict(tag=tag,D=dd,y=dd[:4],
          gap=(o-PC)/PC*100, gapout= 1 if o>PH else -1 if o<PL else 0,
          f15=rng(f15)/o*100, f15rel=rng(f15)/o*100/np.mean(prevR),
          nr4= rng(p)/p[0]['o']*100<=min(prevR[-4:]), comp=np.mean(prevR[-3:])/np.mean(prevR),
          fcol=np.sign(f15[-1]['c']-f15[0]['o']),
          rest=rng(rest)/o*100, restrel=rng(rest)/o*100/np.mean(prevR),
          trend=abs(b[-1]['c']-f15[-1]['c'])/o*100, dow=pd.Timestamp(dd).dayofweek))
df=pd.DataFrame(rows);df.to_pickle('/tmp/bigday.pkl')
print('avg rest-of-day range % (rel to 20d avg day range) by feature buckets; big = restrel top 25%')
q=df.restrel.quantile(.75);df['big']=df.restrel>=q
def show(col,bins=None):
    x=df.copy()
    if bins is not None: x[col]=pd.cut(x[col],bins)
    g=x.groupby(['tag',col],observed=True).agg(n=('big','size'),big=('big','mean'),rel=('restrel','mean'),trend=('trend','mean')).round(2)
    print('\n#',col);print(g.unstack(0).to_string())
show('gap',[-9,-1,-0.5,-0.2,0.2,0.5,1,9]); show('gapout'); show('f15rel',[0,0.2,0.3,0.4,0.6,9]); show('nr4'); show('comp',[0,0.7,0.85,1,1.2,9]); show('dow')
