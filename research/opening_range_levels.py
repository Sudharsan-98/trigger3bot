import json,collections,sys
def load(f,minb):
    d=json.load(open(f)); days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v if m<=925] for k,v in d.items()}
    return days, sorted(x for x in days if len(days[x])>=minb)
def sim(days,DL,start,end,nOR,tf,P):
    res=collections.defaultdict(lambda:collections.Counter())
    for i,d in enumerate(DL):
        if d<start or d>end or i<21: continue
        b=days[d];k=b[0]['o']/25000;tol=P['tol']*k
        cl=[days[x][-1]['c'] for x in DL[i-20:i]];up=days[DL[i-1]][-1]['c']>sum(cl)/20
        H=max(x['h'] for x in b[:nOR]);L=min(x['l'] for x in b[:nOR])
        if (H-L)/k<P['minOR']: continue
        busy=0;cnt=0
        for j in range(nOR+1,len(b)):
            r=b[j];pr=b[j-1]
            if r['m']+tf>870 or cnt>=P['maxtr']: break
            if r['m']<busy: continue
            past=b[nOR:j]
            sig=None
            for lv,nm in ((L,'L'),(H,'H')):
                below=any(z['c']<lv-tol for z in past); above=any(z['c']>lv+tol for z in past)
                # support hold: approaching from above, touch & green close above
                if r['l']<=lv+tol and r['c']>lv and r['c']>r['o'] and pr['c']>lv and not below and nm in P['sup']: sig=(nm+'sup',1,lv);break
                # resistance hold from below
                if r['h']>=lv-tol and r['c']<lv and r['c']<r['o'] and pr['c']<lv and not above and nm in P['res']: sig=(nm+'res',-1,lv);break
                # flip: broke below earlier, now retest from below, rejected
                if below and r['h']>=lv-tol and r['c']<lv and r['c']<r['o'] and pr['c']<lv and nm in P['flipdn']: sig=(nm+'flipDn',-1,lv);break
                if above and r['l']<=lv+tol and r['c']>lv and r['c']>r['o'] and pr['c']>lv and nm in P['flipup']: sig=(nm+'flipUp',1,lv);break
            if not sig: continue
            nm,side,lv=sig
            if P.get('trend') and (side==1)!=up: continue
            e=r['c']; sl=(min(r['l'],lv)-P['buf']*k) if side==1 else (max(r['h'],lv)+P['buf']*k); R=(e-sl)*side
            if R<P['minR']*k or R>P['maxR']*k: continue
            csl=sl;mx=0;nn=0;out=None;xt=None;t2=e+side*P['tg']*R
            for y in b[j+1:]:
                nn+=1
                if (y['l']<=csl+1) if side==1 else (y['h']>=csl-1): out=csl;xt=y['m'];break
                mx=max(mx,y['h']-e if side==1 else e-y['l'])
                if mx>=R: csl=max(csl,e) if side==1 else min(csl,e)
                if mx>=2*R: lv2=e+side*R; csl=max(csl,lv2) if side==1 else min(csl,lv2)
                if (y['h']>=t2+1) if side==1 else (y['l']<=t2-1): out=t2;xt=y['m'];break
                if nn>=P['ts'] and mx<0.5*R: out=y['c'];xt=y['m'];break
                if y['m']>=910: out=y['c'];xt=y['m'];break
            if out is None: out=b[-1]['c'];xt=b[-1]['m']
            pts=(out-e)*side/k-5
            res[nm]['n']+=1;res[nm]['t']+=pts;res[nm][d[:4]]+=pts;res[nm]['w']+=pts>0
            busy=xt+tf;cnt+=1
    return res
def show(res,years):
    for nm,r in sorted(res.items()):
        print(f"  {nm:9} n{r['n']:4} w{round(100*r['w']/r['n'])}% tot {round(r['t']):6} | "+'/'.join(str(round(r[y])) for y in years))
P=dict(tol=5,minOR=20,maxtr=2,buf=5,minR=10,maxR=60,tg=3,ts=12,sup='LH',res='LH',flipdn='LH',flipup='LH')
d5,DL5=load('/home/claude/bt/a5.json',60)
print('5m 2023-26 (OR=first 15m)'); show(sim(d5,DL5,'2023-01-01','2026-12-31',3,5,P),['2023','2024','2025','2026'])
print('5m with trend'); show(sim(d5,DL5,'2023-01-01','2026-12-31',3,5,dict(P,trend=1)),['2023','2024','2025','2026'])
d3,DL3=load('/home/claude/bt/d3.json',100)
P3=dict(P,ts=20)
print('3m 2015-22 (OR=first 15m)'); show(sim(d3,DL3,'2015-03-01','2022-12-31',5,3,P3),[str(y) for y in range(2015,2023)])
