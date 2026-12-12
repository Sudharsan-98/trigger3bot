# Trade-by-trade list for the 5 setups, 2022-09-01 .. 2026-12-11, NIFTY 1-min exits. Points = actual NIFTY points.
import json,gzip,csv,collections,sys,datetime
sys.path.insert(0,'/home/claude/trigger3bot'); import pdh_engine as E
exec(open('research/final_rebuild.py').read().split('T=[]')[0])     # M1, DL, agg, dly, F15, EMA, pivot(), midday()
RS1=0.65*65; COST=5; out=[]
def walk(b,t0,s,ent,sl,tg,tex,eod=912):
    for m,o,h,l,c in b:
        if m<t0: continue
        if (s>0 and l<=sl) or (s<0 and h>=sl): return m,sl,'SL'
        if tg and ((s>0 and h>=tg) or (s<0 and l<=tg)): return m,tg,'Target'
        if tex and m>=tex: return m,o,'Time'
        if m>=eod: return m,c,'15:12 exit'
    return b[-1][0],b[-1][4],'EOD'
def add(D,st,s,lots,t0,ent,sl,tg,tx,px,why):
    pts=(px-ent)*s
    out.append(dict(date=D,setup=st,side='CE' if s>0 else 'PE',lots=lots,entry_time=f"{t0//60:02}:{t0%60:02}",entry=round(ent,1),sl=round(sl,1),
        target=round(tg,1) if tg else '',exit_time=f"{tx//60:02}:{tx%60:02}",exit=round(px,1),reason=why,points=round(pts,1),
        net=round(pts-COST,1),rs=round((pts-COST)*RS1*lots)))
# ---- Midday Breakout / Pivot Retest (one per day, first signal)
ATR={}
for i in range(15,len(DL)):
    D=DL[i]
    ATR[D]=sum(max(dly[DL[j]][0]-dly[DL[j]][1],abs(dly[DL[j]][0]-dly[DL[j-1]][2]),abs(dly[DL[j]][1]-dly[DL[j-1]][2])) for j in range(i-14,i))/14
    c=[]
    p=pivot(D,dly[DL[i-1]],ATR[D])
    if p: c.append(('Pivot Retest',)+p)
    m=midday(D,ATR[D])
    if m: c.append(('Midday Breakout',)+m)
    if not c: continue
    st,t0,s,ent,sl,tg,tex=min(c,key=lambda z:z[1])
    tx,px,why=walk(M1[D],t0,s,ent,sl,tg,tex,915)
    add(D,st,s,1,t0,ent,sl,tg,tx,px,why)
# ---- First 15-min PE (skip gap down >30*K)
for i in range(15,len(DL)):
    D=DL[i];b=M1[D];atr=ATR[D];o0=b[0][1];pc=dly[DL[i-1]][2]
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
    nx=[x for x in b if x[0]>=sig];ent=nx[0][1]
    if hi<=ent: continue
    tx,px,why=walk(b,sig,-1,ent,hi,None,None)
    add(D,'First 15m PE',-1,1,sig,ent,hi,None,tx,px,why)
# ---- Close Location
for i in range(15,len(DL)):
    D=DL[i];ph,pl,pc=dly[DL[i-1]];atr=ATR[D]
    pos=(pc-pl)/(ph-pl);dd=1 if pos>=0.85 else -1 if pos<=0.15 else 0
    if not dd: continue
    f=F15[D];hi=max(z[2] for z in f[:2]);lo=min(z[3] for z in f[:2]);e=None
    for k in range(2,len(f)-1):
        z=f[k]
        if z[0]>660: break
        if dd==1 and z[4]>hi: e=(f[k+1][0],1,max(lo,z[4]-0.5*atr));break
        if dd==-1 and z[4]<lo: e=(f[k+1][0],-1,min(hi,z[4]+0.5*atr));break
        if (dd==1 and z[4]<lo) or (dd==-1 and z[4]>hi): break
    if not e: continue
    t0,s,sl=e;ent=[x for x in M1[D] if x[0]>=t0][0][1];R=(ent-sl)*s
    if R<=0: continue
    tg=ent+s*1.5*R;tx,px,why=walk(M1[D],t0,s,ent,sl,tg,None)
    add(D,'Close Location',s,1,t0,ent,sl,tg,tx,px,why)
# ---- PDH bot (engine signals on 3m; exits replayed on 1m with bot rules)
a3=json.load(open('/home/claude/bt/a3.json'));d3=json.load(open('/home/claude/bt/d3.json'));raw=dict(d3);raw.update(a3)
days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in raw.items() if len(v)>=100};EDL=sorted(days)
def pdh_exit(t):
    b=[x for x in M1[t['D']] if x[0]>=t['em']];s,e,R=t['side'],t['e'],t['R'];csl=t['sl'];t2=t['t2'];mx=0
    if t['nm']=='gapPE':
        for m,o,h,l,c in b:
            if h>=csl: return m,csl,'SL'
            if l<=t2: return m,t2,'Target'
            if m>=912: return m,c,'15:12 exit'
        return b[-1][0],b[-1][4],'EOD'
    for n,(m,o,h,l,c) in enumerate(b):
        if (s>0 and l<=csl) or (s<0 and h>=csl): return m,csl,('SL' if csl==t['sl'] else 'Trail SL')
        mx=max(mx,h-e if s>0 else e-l)
        if mx>=R: csl=max(csl,e) if s>0 else min(csl,e)
        if mx>=2*R: lv=e+s*R; csl=max(csl,lv) if s>0 else min(csl,lv)
        if (s>0 and h>=t2) or (s<0 and l<=t2): return m,t2,'Target'
        if n>=60 and mx<0.5*R: return m,c,'1h time stop'
        if m>=912: return m,c,'15:12 exit'
    return b[-1][0],b[-1][4],'EOD'
for mo in sorted({D[:7] for D in EDL}):
    if mo<'2022-09': continue
    for t in E.run_month(days,EDL,mo)[0]:
        if t.get('open') or t['D'] not in M1 or not M1[t['D']]: continue
        tx,px,why=pdh_exit(t)
        add(t['D'],'PDH bot',t['side'],t.get('lots',1),t['em'],t['e'],t['sl'],t['t2'],tx,px,why)
out=[r for r in out if '2022-09-01'<=r['date']<='2026-12-11']
out.sort(key=lambda r:(r['date'],r['entry_time']))
with open('/home/claude/all_trades.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0].keys()));w.writeheader();w.writerows(out)
print(len(out),"trades")
C=collections.Counter(r['setup'] for r in out);print(C)
Y=collections.defaultdict(lambda:collections.defaultdict(float))
for r in out: Y[r['setup']][r['date'][:4]]+=r['rs']
for s in Y: print(s,{y:round(v) for y,v in sorted(Y[s].items())},round(sum(Y[s].values())))
