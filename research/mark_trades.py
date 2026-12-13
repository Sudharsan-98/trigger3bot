# Oct-Dec 2026 trades (Rules v6 + Close Location 12:00 check, max 2 open) with entry/SL/target/exit for chart marking.
import io,contextlib,json,collections
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open('research/v2_engine_check.py').read().split('OUT=[]')[0],g)
V,M1,DL,dly,ema,EXP,PDH=g['V'],g['M1'],g['DL'],g['dly'],g['ema'],g['EXP'],g['PDH']
def pdh_full(b,t):
    s=t['side'];bb=[x for x in b if x[0]>=t['em']];ent=bb[0][1];sl=t['sl'];R=(ent-sl)*s;csl=sl;best=ent;tg=ent+s*3*R;gap=t['nm']=='gapPE'
    for n,(m,o,h,l,c) in enumerate(bb):
        if (s>0 and l<=csl) or (s<0 and h>=csl): return ent,sl,tg,m,csl,('SL' if csl==sl else ('BE' if abs(csl-ent)<1 else 'LOCK'))
        best=max(best,h) if s>0 else min(best,l)
        if (s>0 and h>=tg) or (s<0 and l<=tg): return ent,sl,tg,m,tg,'TARGET'
        if not gap:
            mx=(best-ent)*s
            if mx>=R: csl=max(csl,ent) if s>0 else min(csl,ent)
            if mx>=2*R: lv=ent+s*R;csl=max(csl,lv) if s>0 else min(csl,lv)
            if n>=60 and mx<0.5*R: return ent,sl,tg,m,c,'1H'
        if m>=912: return ent,sl,tg,m,c,'EOD'
    return ent,sl,tg,bb[-1][0],bb[-1][4],'EOD'
OUT=[]
for i,D in enumerate(DL):
    if D<'2026-10-01': continue
    ctx=V.make_ctx({d:dly[d] for d in DL[max(0,i-30):i]},D,ema[DL[i-1]],D in EXP)
    reg=V.regime([dly[d][2] for d in DL[:i]][-60:]);b=M1[D];pdh=PDH.get(D,[])
    sigs,_=V.signals(b,940,ctx,reg,[t['em'] for t in pdh]);day=[]
    for t in pdh:
        if V.pdh_skip(b,t): continue
        ent,sl,tg,tx,px,why=pdh_full(b,t);day.append(dict(setup='PDH bot',side=t['side'],t_in=t['em'],ent=ent,sl=sl,tg=tg,t_out=tx,px=px,why=why,lots=t.get('lots',1)))
    for s in sigs:
        if s['skip']: continue
        r=V.simulate(b,s)
        if not r or r['state']!='closed': continue
        t_out,px,why=r['t_out'],r['exit'],r['why']
        if s['key']=='cl' and t_out>720:          # 12:00 check
            c12=[x for x in b if x[0]==720][0][4]
            if (c12-r['entry'])*s['side']<0.3*r['R']: t_out,px,why=720,c12,'12:00'
        day.append(dict(setup=V.NAMES[s['key']],side=s['side'],t_in=s['t'],ent=r['entry'],sl=r['sl'],tg=r.get('tg'),t_out=t_out,px=px,why=why,lots=1,trail=r['csl'] if why=='TRAIL' else None))
    day.sort(key=lambda x:x['t_in']);tk=[]
    for x in day:
        if V.take_or_skip(x['t_in'],[(y['t_in'],y['t_out']) for y in tk]): tk.append(x)
    for x in tk: x['date']=D;x['pts']=round((x['px']-x['ent'])*x['side'],1)
    OUT+=tk
json.dump(OUT,open('/home/claude/mark_trades.json','w'))
c=collections.Counter(x['date'][:7] for x in OUT);print(len(OUT),dict(c))
for x in OUT[:5]: print(x)
