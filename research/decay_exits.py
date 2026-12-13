# Option-realistic P&L (delta/theta model fitted on 11 real StockMock ITM trades) and earlier time exits.
import math,collections,datetime,io,contextlib
T=[(-1,25980.2,25979.7,4.95,282.3,254.1,7),(-1,25894.8,25964.4,1.62,256.3,206.8,7),(-1,25636.3,25600.8,5.2,264.4,249.2,6),
(-1,25735.7,25592.1,0.53,199.8,309.6,5),(-1,25687.6,25625.3,5.45,211.4,219.6,5),(-1,25638.8,25625.3,3.7,191.0,191.3,5),(-1,25625.7,25616.2,0.13,203.6,211.7,4),
(1,25975.9,26119.4,1.47,274.1,396.8,7),(-1,25924.6,25917.8,4.7,228.8,207.4,6),(-1,25881.8,25744.7,5.2,219.5,293.0,5),(1,25697.8,25906.2,3.45,213.8,366.7,4)]
best=None
for d in [x/100 for x in range(50,101,2)]:
    for k in [x/4 for x in range(4,80)]:
        e=sum((d*(b-a)*s-k/math.sqrt(dte)*h-(oo-oi))**2 for s,a,b,h,oi,oo,dte in T)
        if not best or e<best[0]: best=(e,d,k)
_,DL_,K_=best;print(f"model: option pts = {DL_:.2f} x NIFTY pts - {K_:.1f}/sqrt(DTE) per hour | rmse {math.sqrt(best[0]/len(T)):.1f}")
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open('research/final_system.py').read(),g)
SIG,sim0=g['SIG'],g['sim']
def dte(D):
    d=datetime.date.fromisoformat(D);wd=3 if d<datetime.date(2025,9,1) else 1
    n=(wd-d.weekday())%7
    return n if n>0 else 7          # on expiry day the next-week option is used
def run(eod_by_setup):
    out=[]
    for S in SIG:
        S2=dict(S,exit=dict(S['exit']))
        e=eod_by_setup.get(S['setup'])
        if e: S2['exit']['eod']=e
        if S2['exit']['k']=='time' and e: S2['exit']['cap']=min(S2['exit']['cap'],e)
        r=sim0(S2)
        if not r: continue
        h=(r['t_out']-r['t_in'])/60
        opt=DL_*r['points']-K_/math.sqrt(dte(r['date']))*h-2
        r['opt']=opt;r['rs_opt']=opt*65*S['lots'];out.append(r)
    return out
def summ(nm,L,setups=None):
    if setups: L=[r for r in L if r['setup'] in setups]
    Y=collections.defaultdict(float)
    for r in L: Y[r['date'][:4]]+=r['rs_opt']
    print(f"{nm:40} n{len(L):4} Rs{sum(Y.values())/1e5:+.2f}L win{sum(r['opt']>0 for r in L)/len(L):.0%} | "+' '.join(f"{y[2:]}:{v/1000:+.0f}k" for y,v in sorted(Y.items())))
base=run({});summ("ALL setups, current exits",base)
for s in sorted({r['setup'] for r in base}): summ("  "+s,base,{s})
print("\n== earlier day-end exit for each hold-to-close setup ==")
for s in ['Pivot Retest','First 15m PE','Close Location','VWAP Reclaim CE','Expiry Momentum','PDH bot','Midday Breakout']:
    for e in (912,870,840,810,780,750,720,690):
        summ(f"{s} exit by {e//60}:{e%60:02}",run({s:e}),{s})
    print()
