# Run v2_engine.py (the bot's code) over 2022-09..2026-12 and compare with research/final_system.py trades.
import sys,json,gzip,csv,collections,datetime
sys.path.insert(0,'/home/claude/trigger3bot'); import v2_engine as V, pdh_engine as E
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D].append((int(m),float(o),float(h),float(l),float(c)))
DL=sorted(D for D in M1 if len(M1[D])>=300);DS=set(DL)
dly={D:(max(x[2] for x in M1[D]),min(x[3] for x in M1[D]),M1[D][-1][4]) for D in DL}
# EMA state at end of each day
ema={};e=None
for D in DL:
    e=V.ema_update(e,[z[4] for z in V.agg(M1[D],15)])[-1];ema[D]=e
def expiry_days():
    X=set();d=datetime.date(2022,9,1)
    while d<=datetime.date(2026,12,11):
        if d.weekday()==(3 if d<datetime.date(2025,9,1) else 1):
            x=d
            while x.isoformat() not in DS and x>d-datetime.timedelta(days=4): x-=datetime.timedelta(days=1)
            if x.isoformat() in DS: X.add(x.isoformat())
        d+=datetime.timedelta(days=1)
    return X
EXP=expiry_days()
# PDH engine trades
a3=json.load(open('/home/claude/bt/a3.json'));d3=json.load(open('/home/claude/bt/d3.json'));raw=dict(d3);raw.update(a3)
days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in raw.items() if len(v)>=100};EDL=sorted(days)
PDH=collections.defaultdict(list)
for mo in sorted({D[:7] for D in EDL}):
    if mo<'2022-09': continue
    for t in E.run_month(days,EDL,mo)[0]:
        if not t.get('open'): PDH[t['D']].append(t)
def pdh_sim(b,t,cost=5):
    """same exit rules as final_system for PDH"""
    s=t['side'];bb=[x for x in b if x[0]>=t['em']];ent=bb[0][1];sl=t['sl'];R=(ent-sl)*s;csl=sl;best=ent;tg=ent+s*3*R;gap=t['nm']=='gapPE'
    for n,(m,o,h,l,c) in enumerate(bb):
        if (s>0 and l<=csl) or (s<0 and h>=csl): return ent,csl,m
        best=max(best,h) if s>0 else min(best,l)
        if (s>0 and h>=tg) or (s<0 and l<=tg): return ent,tg,m
        if not gap:
            mx=(best-ent)*s
            if mx>=R: csl=max(csl,ent) if s>0 else min(csl,ent)
            if mx>=2*R: lv=ent+s*R;csl=max(csl,lv) if s>0 else min(csl,lv)
            if n>=60 and mx<0.5*R: return ent,c,m
        if m>=912: return ent,c,m
    return ent,bb[-1][4],bb[-1][0]
OUT=[]
for i,D in enumerate(DL):
    if D<'2022-09-01' or i<22: continue
    hist={d:dly[d] for d in DL[max(0,i-30):i]}
    ctx=V.make_ctx(hist,D,ema[DL[i-1]],D in EXP)
    if not ctx: continue
    reg=V.regime([dly[d][2] for d in DL[:i]][-60:])
    b=M1[D]
    pdh=PDH.get(D,[])
    sigs,rawd=V.signals(b,940,ctx,reg,[t['em'] for t in pdh])
    day=[]
    for t in pdh:
        if V.pdh_skip(b,t): continue
        ent,px,tx=pdh_sim(b,t);day.append(dict(date=D,setup='PDH bot',t_in=t['em'],t_out=tx,points=(px-ent)*t['side'],lots=t.get('lots',1)))
    for s in sigs:
        if s['skip']: continue
        r=V.simulate(b,s)
        if not r or r['state']!='closed': continue
        day.append(dict(date=D,setup=V.NAMES[s['key']],t_in=s['t'],t_out=r['t_out'],points=(r['exit']-r['entry'])*s['side'],lots=1))
    day.sort(key=lambda x:x['t_in']);taken=[]
    for x in day:
        if V.take_or_skip(x['t_in'],[(y['t_in'],y['t_out']) for y in taken]): taken.append(x)
    OUT+=taken
for x in OUT: x['rs']=(x['points']-5)*0.65*65*x['lots']
ref=list(csv.DictReader(open('/home/claude/final_trades.csv')))
mk=lambda r:(r['date'],r['setup'],int(r['t_in']))
A={mk(r):r for r in OUT};B={mk(r):r for r in ref}
print("engine trades",len(OUT),"| research trades",len(ref),"| same",len(set(A)&set(B)),"| only engine",len(set(A)-set(B)),"| only research",len(set(B)-set(A)))
d=[abs(A[k]['points']-float(B[k]['points'])) for k in set(A)&set(B)];print("points diff >0.5:",sum(x>0.5 for x in d))
print("engine Rs",round(sum(x['rs'] for x in OUT)),"| research Rs",round(sum(float(r['rs']) for r in ref)))
for k in sorted(set(A)^set(B))[:15]: print("diff",k, 'engine' if k in A else 'research')
M=collections.defaultdict(float);N=collections.Counter()
for x in OUT:
    if x['date']>='2026': M[x['date'][:7]]+=x['rs'];N[x['date'][:7]]+=1
print("2026:",' | '.join(f"{m[5:]}:{v:+.0f}({N[m]})" for m,v in sorted(M.items())),"| total",round(sum(M.values())))
import json as _j
dec=[dict(date=x['date'],setup=x['setup'],t_in=x['t_in'],t_out=x['t_out'],points=round(x['points'],1),lots=x['lots']) for x in OUT if x['date']>='2026-12']
_j.dump(dec,open('/home/claude/dec_trades.json','w'))
