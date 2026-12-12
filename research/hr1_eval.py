import pickle,collections
A=pickle.load(open('/tmp/hr1_all.pkl','rb'))
FILT={'all':lambda r:True,
 'range small (<0.5 avg)':lambda r:r['rr']<0.5,'range mid (0.5-0.8)':lambda r:0.5<=r['rr']<0.8,'range big (>0.8)':lambda r:r['rr']>=0.8,
 'break with 1hr colour':lambda r:r['s']==r['hrcol'],'break against 1hr colour':lambda r:r['s']==-r['hrcol'],
 'break same side as gap':lambda r:r['gap']*r['s']>0,'break against gap':lambda r:r['gap']*r['s']<0,
 'strong break candle (body>60%)':lambda r:r['body']>0.6,'break before 11:30':lambda r:r['em']<=690,'break after 11:30':lambda r:r['em']>690,
 'CE only':lambda r:r['s']>0,'PE only':lambda r:r['s']<0}
def per(D): return 'A' if D<'2025' else 'B'
res=[]
groups=collections.defaultdict(list)
for r in A: groups[(r['t'],r['slm'],r['tg'],r['be'])].append(r)
for key,rows in groups.items():
    for fn,f in FILT.items():
        X=[r for r in rows if f(r)]
        if len(X)<60: continue
        Y=collections.defaultdict(float)
        for r in X: Y[r['D'][:4]]+=r['v']
        a=sum(r['v'] for r in X if per(r['D'])=='A');b=sum(r['v'] for r in X if per(r['D'])=='B')
        na=sum(1 for r in X if per(r['D'])=='A');nb=len(X)-na
        if na<30 or nb<20: continue
        res.append(dict(key=key,f=fn,n=len(X),avg=sum(r['v'] for r in X)/len(X),a=a/na,b=b/nb,A=a,B=b,yrs=sum(v>0 for v in Y.values()),ny=len(Y),Y=dict(Y),
                        win=sum(r['v']>0 for r in X)/len(X),R=sum(r['R'] for r in X)/len(X)))
good=[r for r in res if r['a']>0 and r['b']>0]
print("configs",len(res),"| positive in BOTH 2022-24 and 2025-26:",len(good))
good.sort(key=lambda r:min(r['a'],r['b']),reverse=True)
for r in good[:30]:
    t,slm,tg,be=r['key']
    print(f"{t:8} SL={slm:5} TG={str(tg):4} BE={'Y' if be else 'N'} | {r['f']:30} | n{r['n']:4} win{r['win']:4.0%} avgR{r['R']:4.0f} | 22-24 {r['a']:+5.1f}/tr ({r['A']:+5.0f}) | 25-26 {r['b']:+5.1f}/tr ({r['B']:+5.0f}) | +yrs {r['yrs']}/{r['ny']} | "+' '.join(f"{y[2:]}:{v:+.0f}" for y,v in sorted(r['Y'].items())))
pickle.dump(res,open('/tmp/hr1_res.pkl','wb'))
