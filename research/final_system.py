# FINAL Rules_5 system, one place. Signals use only data before the entry minute. Exits on 1-min. Portfolio: max 2 open trades.
import json,gzip,csv,collections,sys,datetime
sys.path.insert(0,'/home/claude/trigger3bot'); import pdh_engine as E
exec(open('research/final_rebuild.py').read().split('T=[]')[0])     # M1, DL, agg, dly, F15, EMA, pivot(), midday()
DS=set(DL)
ATR={}
for i in range(15,len(DL)):
    D=DL[i];ATR[D]=sum(max(dly[DL[j]][0]-dly[DL[j]][1],abs(dly[DL[j]][0]-dly[DL[j-1]][2]),abs(dly[DL[j]][1]-dly[DL[j-1]][2])) for j in range(i-14,i))/14
cl=[dly[D][2] for D in DL];ema=None;REG={}
for i,D in enumerate(DL):
    if i>=21: pc=cl[i-1];r=pc/cl[i-21]-1;REG[D]='up' if r>0.02 and pc>ema else 'down' if r<-0.02 and pc<ema else 'range'
    ema=cl[i] if ema is None else ema+(cl[i]-ema)*2/21
PREV={DL[i]:DL[i-1] for i in range(1,len(DL))}
def before(D,t): return [x for x in M1[D] if x[0]<t]
SIG=[]   # dict(date,setup,side(+1/-1),t (entry minute),sl,lots,exit=dict)
# ---------- 1. PDH bot (engine) + range-extreme skip
a3=json.load(open('/home/claude/bt/a3.json'));d3=json.load(open('/home/claude/bt/d3.json'));raw=dict(d3);raw.update(a3)
days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in raw.items() if len(v)>=100};EDL=sorted(days)
for mo in sorted({D[:7] for D in EDL}):
    if mo<'2022-09': continue
    for t in E.run_month(days,EDL,mo)[0]:
        D=t['D']
        if t.get('open') or D not in ATR: continue
        b=before(D,t['em']);hi=max(x[2] for x in b);lo=min(x[3] for x in b);pos=(t['e']-lo)/max(hi-lo,1e-9)
        if (t['side']<0 and pos<=0.02) or (t['side']>0 and pos>=0.98): continue
        SIG.append(dict(date=D,setup='PDH bot',side=t['side'],t=t['em'],sl=t['sl'],lots=t.get('lots',1),exit=dict(k='pdh',gap=t['nm']=='gapPE')))
# ---------- 4/5. Pivot Retest PE + Midday Breakout (first of the two per day) + filters
for D in ATR:
    P=PREV[D];c=[]
    p=pivot(D,dly[P],ATR[D])
    if p: c.append(('Pivot Retest',)+p)
    m=midday(D,ATR[D])
    if m: c.append(('Midday Breakout',)+m)
    if not c: continue
    st,t0,s,ent,sl,tg,tex=min(c,key=lambda z:z[1])
    ph,pl,pc=dly[P];o=M1[D][0][1];gap=(o-pc)/pc
    if st=='Pivot Retest':
        if (pc-pl)/(ph-pl)<=0.20 or ent>o: continue
        SIG.append(dict(date=D,setup=st,side=-1,t=t0,sl=sl,lots=1,exit=dict(k='trail',start=0.5,dist=0.5*ATR[D])))
    else:
        if (s>0 and gap<-0.002) or (s<0 and gap>0.002): continue
        SIG.append(dict(date=D,setup=st,side=s,t=t0,sl=sl,lots=1,exit=dict(k='time',hold=120,cap=915)))
# ---------- 2. First 15m PE
for D in ATR:
    b=M1[D];atr=ATR[D];o0=b[0][1];pc=dly[PREV[D]][2]
    if (o0-pc)/(o0/25000)<-30: continue
    f=agg(b,5);hi=max(z[2] for z in f[:3]);lo=min(z[3] for z in f[:3])
    if hi-lo>0.3*atr: continue
    sd=0;sig=None
    for z in f[3:]:
        if z[0]>660: break
        if sd==0: sd=1 if z[4]>hi else -1 if z[4]<lo else 0;continue
        if (sd==1 and z[4]<lo) or (sd==-1 and z[4]>hi): break
        lv=hi if sd==1 else lo
        if (z[3]<=lv if sd==1 else z[2]>=lv) and (z[4]>lv if sd==1 else z[4]<lv):
            if sd==-1: sig=z[0]+5
            break
    if not sig: continue
    bb=before(D,sig)
    if max(x[2] for x in bb)-min(x[3] for x in bb)<0.3*atr: continue
    SIG.append(dict(date=D,setup='First 15m PE',side=-1,t=sig,sl=hi,lots=1,exit=dict(k='eod')))
# ---------- 3. Close Location
for D in ATR:
    ph,pl,pc=dly[PREV[D]];atr=ATR[D];pos=(pc-pl)/(ph-pl);dd=1 if pos>=0.85 else -1 if pos<=0.15 else 0
    if not dd: continue
    f=F15[D];hi=max(z[2] for z in f[:2]);lo=min(z[3] for z in f[:2])
    for k in range(2,len(f)-1):
        z=f[k]
        if z[0]>660: break
        if dd==1 and z[4]>hi: SIG.append(dict(date=D,setup='Close Location',side=1,t=f[k+1][0],sl=max(lo,z[4]-0.5*atr),lots=1,exit=dict(k='target',r=1.5)));break
        if dd==-1 and z[4]<lo: SIG.append(dict(date=D,setup='Close Location',side=-1,t=f[k+1][0],sl=min(hi,z[4]+0.5*atr),lots=1,exit=dict(k='target',r=1.5)));break
        if (dd==1 and z[4]<lo) or (dd==-1 and z[4]>hi): break
# ---------- 7. Expiry Momentum (CE only in up-trend)
def expiry_days():
    X=set();d=datetime.date(2022,9,1)
    while d<=datetime.date(2026,12,11):
        if d.weekday()==(3 if d<datetime.date(2025,9,1) else 1):
            x=d
            while x.isoformat() not in DS and x>d-datetime.timedelta(days=4): x-=datetime.timedelta(days=1)
            if x.isoformat() in DS: X.add(x.isoformat())
        d+=datetime.timedelta(days=1)
    return X
for D in sorted(expiry_days()):
    if D not in ATR: continue
    b=M1[D];atr=ATR[D];o=b[0][1];f=[x for x in agg(b,5) if x[0]<780]
    avg=sum((z[2]+z[3]+z[4])/3 for z in f)/len(f);c=f[-1][4];mv=c-o
    s=1 if (mv>0.2*atr and c>avg) else -1 if (mv<-0.2*atr and c<avg) else 0
    if s==1 and REG.get(D)!='up': s=0
    if s: SIG.append(dict(date=D,setup='Expiry Momentum',side=s,t=780,sl=None,slk=0.2*atr,lots=1,exit=dict(k='eod',eod=915)))
# ---------- 6. VWAP Reclaim CE (only if no other setup entered earlier that day)
first=collections.defaultdict(lambda:9999)   # earliest signal of setups 1-5 that day, even if a filter skipped it
for r in csv.DictReader(open('/home/claude/all_trades.csv')):
    first[r['date']]=min(first[r['date']],int(r['entry_time'][:2])*60+int(r['entry_time'][3:]))
for D in ATR:
    f=F15[D];atr=ATR[D];cum=0;avg=[]
    for k,z in enumerate(f): cum+=(z[2]+z[3]+z[4])/3;avg.append(cum/(k+1))
    for k in range(5,len(f)-1):
        z=f[k]
        if z[0]<660: continue
        if z[0]>870: break
        if all(f[j][4]<avg[j] for j in range(k-4,k)) and z[4]>avg[k] and z[4]>f[k-1][2]:
            t=f[k+1][0]
            if first[D]>t: SIG.append(dict(date=D,setup='VWAP Reclaim CE',side=1,t=t,sl=min(y[3] for y in f[max(0,k-5):k+1])-0.05*atr,lots=1,exit=dict(k='trail',start=1,dist=0.3*atr)))
            break
# ---------- exit simulator
def sim(S,delay=0,cost=5):
    D=S['date'];t=S['t']+delay;s=S['side'];b=[x for x in M1[D] if x[0]>=t]
    if not b: return None
    ent=b[0][1];sl=S['sl'] if S['sl'] is not None else ent-s*S['slk']
    R=(ent-sl)*s
    if R<=0: return None
    X=S['exit'];csl=sl;best=ent;eod=X.get('eod',912);tex=min(t+X['hold'],X['cap']) if X['k']=='time' else None
    tg=ent+s*X['r']*R if X['k']=='target' else (ent+s*3*R if X['k']=='pdh' else None)
    for n,(m,o,h,l,c) in enumerate(b):
        if (s>0 and l<=csl) or (s<0 and h>=csl): px,why=csl,'SL';break
        best=max(best,h) if s>0 else min(best,l)
        if tg and ((s>0 and h>=tg) or (s<0 and l<=tg)): px,why=tg,'Target';break
        if X['k']=='pdh' and not X['gap']:
            mx=(best-ent)*s
            if mx>=R: csl=max(csl,ent) if s>0 else min(csl,ent)
            if mx>=2*R: lv=ent+s*R;csl=max(csl,lv) if s>0 else min(csl,lv)
            if n>=60 and mx<0.5*R: px,why=c,'1h stop';break
        if X['k']=='trail' and (best-ent)*s>=X['start']*R:
            nl=best-s*X['dist'];csl=max(csl,nl) if s>0 else min(csl,nl)
        if tex and m>=tex: px,why=o,'Time';break
        if m>=eod: px,why=c,'EOD';break
    else: px,why,m=b[-1][4],'EOD',b[-1][0]
    pts=(px-ent)*s
    return dict(date=D,setup=S['setup'],side='CE' if s>0 else 'PE',lots=S['lots'],t_in=t,t_out=m,entry=ent,sl=sl,exit=px,why=why,points=pts,net=pts-cost,rs=(pts-cost)*0.65*65*S['lots'])
def portfolio(delay=0,cost=5,cap=2):
    T=[sim(S,delay,cost) for S in SIG];T=[x for x in T if x]
    T.sort(key=lambda x:(x['date'],x['t_in']));out=[];skipped=0
    by=collections.defaultdict(list)
    for x in T: by[x['date']].append(x)
    for D,L in by.items():
        taken=[]
        for x in L:
            if sum(1 for y in taken if y['t_in']<=x['t_in']<y['t_out'])>=cap: skipped+=1;continue
            taken.append(x)
        out+=taken
    return out,skipped
def report(nm,T):
    Y=collections.defaultdict(float);M=collections.defaultdict(float)
    for r in T: Y[r['date'][:4]]+=r['rs'];M[r['date'][:7]]+=r['rs']
    eq=pk=dd=0
    for r in T: eq+=r['rs'];pk=max(pk,eq);dd=min(dd,eq-pk)
    gp=sum(r['net'] for r in T if r['net']>0);gl=-sum(r['net'] for r in T if r['net']<0)
    print(f"{nm:34} n{len(T):4} win{sum(r['net']>0 for r in T)/len(T):.0%} PF{gp/gl:.2f} Rs{sum(Y.values())/1e5:+.2f}L DD Rs{dd/1000:.1f}k lossM {sum(v<0 for v in M.values())}/{len(M)} | "+' '.join(f"{y[2:]}:{v/1000:+.0f}k" for y,v in sorted(Y.items())))
    return Y,M
