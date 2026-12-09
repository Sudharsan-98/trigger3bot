exec(open('/tmp/lvl4.py').read().split("A=load(")[0])
import collections,pandas as pd
def gap(days,DL,a,b_,P):
    T=[]
    for i,d in enumerate(DL):
        if d<a or d>b_ or i<21: continue
        b=days[d];p=days[DL[i-1]];k=b[0]['o']/25000
        PL=min(x['l'] for x in p)
        f=a15(b);FH,FL=f[0]['h'],f[0]['l']
        if not FH<PL+P['ov']*k: continue
        for j in range(1,len(f)):
            r=f[j];pr=f[j-1]
            if r['e']>P['last']: break
            if not(r['c']<FL and pr['c']>=FL): continue
            e=r['c']
            sl={'mid':(FH+FL)/2,'far':FH,'cndl':r['h']+5*k}[P['sl']]
            R=(sl-e)
            if R<=5*k or R>P['maxR']*k: break
            tg=e-P['rr']*R if P['rr'] else None
            out=None;csl=sl;mx=0
            for y in b:
                if y['m']<r['e']: continue
                if y['h']>=csl: out=csl;xm=y['m'];break
                mx=max(mx,e-y['l'])
                if P['be'] and mx>=R: csl=min(csl,e)
                if tg and y['l']<=tg: out=tg;xm=y['m'];break
                if y['m']>=912: out=y['c'];xm=y['m'];break
            if out is None: out=b[-1]['c'];xm=b[-1]['m']
            T.append(dict(D=d,em=r['e'],xm=xm,v=(e-out)/k-5)); break
    return pd.DataFrame(T)
A=load('/home/claude/bt/a3.json');Dd=load('/home/claude/bt/d3.json')
rows=[]
for sl in ['mid','far','cndl']:
  for rr in [0,2,3]:
    for be in [0,1]:
      for last in [690,780]:
        P=dict(ov=0,last=last,sl=sl,maxR=150,rr=rr,be=be)
        n=gap(*A,'2023-01-01','2026-12-31',P);o=gap(*Dd,'2015-03-01','2022-12-31',P)
        yrs=pd.concat([o,n]).assign(y=lambda x:x.D.str[:4]).groupby('y').v.sum()
        rows.append((sl,rr,be,last,len(o)+len(n),round(o.v.sum()),round(n.v.sum()),int((yrs>0).sum()),len(yrs)))
r=pd.DataFrame(rows,columns=['sl','rr','be','last','n','old','new','posY','Y']);print(r.to_string());print('variants positive in both:',((r.old>0)&(r.new>0)).sum(),'/',len(r))
# overlap with bot trades (mid, EOD, last 780)
P=dict(ov=0,last=780,sl='mid',maxR=150,rr=0,be=0)
g=pd.concat([gap(*Dd,'2015-03-01','2022-12-31',P),gap(*A,'2023-01-01','2026-12-31',P)])
bot=pd.read_pickle('/tmp/why.pkl')
bd=set(bot.D)
g['botday']=g.D.isin(bd)
print(g.groupby('botday').v.agg(['count','sum']).round())
# bot P&L on gap days
gd=set(g.D); print('bot trades on gap-PE days:',len(bot[bot.D.isin(gd)]),'pts',round(bot[bot.D.isin(gd)].v.sum()))
print('bot total',round(bot.v.sum()),'| bot + gap trades on non-bot days',round(bot.v.sum()+g[~g.botday].v.sum()),'| bot + all gap',round(bot.v.sum()+g.v.sum()))
