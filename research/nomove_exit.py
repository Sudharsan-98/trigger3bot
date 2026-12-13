import io,contextlib,math,collections,datetime
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open('research/final_system.py').read(),g)
SIG,M1,REG=g['SIG'],g['M1'],g['REG']
def dte(D):
    d=datetime.date.fromisoformat(D);wd=3 if d<datetime.date(2025,9,1) else 1;n=(wd-d.weekday())%7;n=n if n>0 else 7
    return n if n>=4 else n+7
def sim(S,N=None,thr=0.3,apply=set()):
    D=S['date'];t=S['t'];s=S['side'];b=[x for x in M1[D] if x[0]>=t]
    if not b: return None
    ent=b[0][1];sl=S['sl'] if S['sl'] is not None else ent-s*S['slk'];R=(ent-sl)*s
    if R<=0: return None
    X=S['exit'];csl=sl;best=ent;eod=X.get('eod',912);tex=min(t+X['hold'],X['cap']) if X['k']=='time' else None
    tg=ent+s*X['r']*R if X['k']=='target' else (ent+s*3*R if X['k']=='pdh' else None)
    chk=t+N if (N and S['setup'] in apply) else None
    if S['setup']=='Close Location': chk2=720
    else: chk2=None
    for n,(m,o,h,l,c) in enumerate(b):
        if (s>0 and l<=csl) or (s<0 and h>=csl): px=csl;break
        best=max(best,h) if s>0 else min(best,l)
        if tg and ((s>0 and h>=tg) or (s<0 and l<=tg)): px=tg;break
        if X['k']=='pdh' and not X['gap']:
            mx=(best-ent)*s
            if mx>=R: csl=max(csl,ent) if s>0 else min(csl,ent)
            if mx>=2*R: lv=ent+s*R;csl=max(csl,lv) if s>0 else min(csl,lv)
            if n>=60 and mx<0.5*R: px=c;break
        if X['k']=='trail' and (best-ent)*s>=X['start']*R:
            nl=best-s*X['dist'];csl=max(csl,nl) if s>0 else min(csl,nl)
        if chk2 and m==chk2 and (c-ent)*s<0.3*R: px=c;break
        if chk and m==chk and (c-ent)*s<thr*R: px=c;break
        if tex and m>=tex: px=o;break
        if m>=eod: px=c;break
    else: px,m=b[-1][4],b[-1][0]
    pts=(px-ent)*s;h=(m-t)/60
    return dict(date=D,setup=S['setup'],t_in=t,t_out=m,v=(0.65*pts-9/math.sqrt(dte(D))*h-2)*65*S['lots'],side=S['side'])
def run(**kw):
    T=[x for x in (sim(S,**kw) for S in SIG) if x]
    T=[x for x in T if not(x['side']<0 and REG.get(x['date'])=='up')]       # rule 1
    T.sort(key=lambda x:(x['date'],x['t_in']));out=[];by=collections.defaultdict(list)
    for x in T: by[x['date']].append(x)
    for D,L in by.items():
        tk=[]
        for x in L:
            if sum(1 for y in tk if y['t_in']<=x['t_in']<y['t_out'])>=2: continue
            tk.append(x)
        out+=tk
    return out
def rep(nm,T):
    Y=collections.defaultdict(float);eq=pk=dd=0
    for x in T: Y[x['date'][:4]]+=x['v'];eq+=x['v'];pk=max(pk,eq);dd=min(dd,eq-pk)
    print(f"{nm:46} Rs{eq/1e5:+.2f}L DD{dd/1000:+.0f}k | "+' '.join(f"{y[2:]}:{v/1000:+.0f}k" for y,v in sorted(Y.items())))
rep("rule1 only (no PE in up-trend)",run())
HOLD={'Pivot Retest','First 15m PE','VWAP Reclaim CE','PDH bot'}
for N in (60,90,120,150,180):
    for thr in (0.2,0.3,0.5):
        rep(f"+ no-move exit: {N}m < {thr}R (Piv,F15,VWAP,PDH)",run(N=N,thr=thr,apply=HOLD))
for s in HOLD: rep(f"+ 120m<0.3R only {s}",run(N=120,thr=0.3,apply={s}))
