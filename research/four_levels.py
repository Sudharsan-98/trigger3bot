import json,collections
def load(f):
    d=json.load(open(f)); days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v if m<=927] for k,v in d.items()}
    return days, sorted(x for x in days if len(days[x])>=100)
def a15(b):
    o=[]
    for y in b:
        s=555+(y['m']-555)//15*15
        if not o or o[-1]['s']!=s: o.append(dict(s=s,e=s+15,o=y['o'],h=y['h'],l=y['l'],c=y['c']))
        else: g=o[-1]; g['h']=max(g['h'],y['h']); g['l']=min(g['l'],y['l']); g['c']=y['c']
    return o
def sim(days,DL,a,b_,P):
    R_=collections.defaultdict(collections.Counter)
    for i,d in enumerate(DL):
        if d<a or d>b_ or i<21: continue
        b=days[d];p=days[DL[i-1]];k=b[0]['o']/25000
        PH=max(x['h'] for x in p);PL=min(x['l'] for x in p)
        f=a15(b);FH,FL=f[0]['h'],f[0]['l']
        if P.get('inside') and not (PL<FL and FH<PH): continue
        done=False
        for j in range(1,len(f)):
            r=f[j];pr=f[j-1]
            if r['e']>P['last'] or done: break
            sig=None
            if 'brk' in P['mode']:
                if r['c']>FH and pr['c']<=FH and PH-r['c']>P['room']*k: sig=(1,FL if P['sl']=='far' else (FH+FL)/2,PH,'brkUp->PDH')
                elif r['c']<FL and pr['c']>=FL and r['c']-PL>P['room']*k: sig=(-1,FH if P['sl']=='far' else (FH+FL)/2,PL,'brkDn->PDL')
            if not sig and 'fail' in P['mode']:
                if pr['c']>FH and r['c']<FH and r['c']<r['o'] and r['c']-PL>P['room']*k: sig=(-1,max(pr['h'],r['h'])+5*k,FL if P['tg']=='near' else PL,'failUp->down')
                elif pr['c']<FL and r['c']>FL and r['c']>r['o'] and PH-r['c']>P['room']*k: sig=(1,min(pr['l'],r['l'])-5*k,FH if P['tg']=='near' else PH,'failDn->up')
            if not sig: continue
            side,sl,tg,nm=sig;e=r['c'];R=(e-sl)*side
            if R<=5*k or R>P['maxR']*k: continue
            out=None
            for y in b:
                if y['m']<r['e']: continue
                if (y['l']<=sl) if side==1 else (y['h']>=sl): out=sl;break
                if (y['h']>=tg) if side==1 else (y['l']<=tg): out=tg;break
                if y['m']>=912: out=y['c'];break
            if out is None: out=b[-1]['c']
            pts=(out-e)*side/k-5; x=R_[nm]; x['n']+=1; x['t']+=pts; x[d[:4]]+=pts; x['w']+=pts>0; done=True
    return R_
def show(lab,R_):
    for nm,x in sorted(R_.items()):
        ys=sorted(y for y in x if y.isdigit()); pos=sum(x[y]>0 for y in ys)
        print(f"{lab:28} {nm:12} n{x['n']:4} w{round(100*x['w']/x['n'])}% tot {round(x['t']):6} pos {pos}/{len(ys)} | "+' '.join(f"{y[2:]}:{round(x[y])}" for y in ys))
A=load('/home/claude/bt/a3.json');D=load('/home/claude/bt/d3.json')
for lab,P in [('break->PDH/PDL, SL far',dict(mode='brk',sl='far',room=40,maxR=150,last=780)),('break, SL mid',dict(mode='brk',sl='mid',room=40,maxR=150,last=780)),('break, inside days',dict(mode='brk',sl='mid',room=40,maxR=150,last=780,inside=1)),('fail->other side',dict(mode='fail',tg='near',room=20,maxR=80,last=840)),('fail->PDH/PDL',dict(mode='fail',tg='far',room=40,maxR=80,last=840)),('fail, inside days',dict(mode='fail',tg='near',room=20,maxR=80,last=840,inside=1))]:
    show('23-26 '+lab,sim(*A,'2023-01-01','2026-12-31',P)); show('15-22 '+lab,sim(*D,'2015-03-01','2022-12-31',P))
