# Rules_3: setups 1-5 skip PE when 20-day trend up (prev close >+2% vs 20 days ago and > EMA20) AND ATR < 180 pts.
import io,contextlib,collections
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open('research/trail_check.py').read(),g)
G=g['g'];DL,dly,ATR,tot=G['DL'],G['dly'],G['ATR'],G['tot']
SYS=g['others']+g['new']+g['VWn']+g['EXP']
cl=[dly[D][2] for D in DL];ema=None;REG={}
for i,D in enumerate(DL):
    if i>=21: pc=cl[i-1];r=pc/cl[i-21]-1;REG[D]='up' if r>0.02 and pc>ema else 'down' if r<-0.02 and pc<ema else 'range'
    ema=cl[i] if ema is None else ema+(cl[i]-ema)*2/21
S15={'PDH bot','First 15m PE','Close Location','Pivot Retest','Midday Breakout'}
def blocked(r,atrmax=180,reg='up'):
    return r.get('setup') in S15 and r.get('side')=='PE' and REG.get(r['date'])==reg and ATR.get(r['date'],999)<atrmax
B=[r for r in SYS if blocked(r)]
Y=collections.defaultdict(float)
for r in B: Y[r['date'][:4]]+=r['rs']
print(f"blocked PE trades: {len(B)} win {sum(r['net']>0 for r in B)/len(B):.0%} Rs{sum(r['rs'] for r in B):+,.0f} |",{y:round(v) for y,v in sorted(Y.items())})
print("by setup:",collections.Counter(r['setup'] for r in B))
for a in (150,165,200,220,9999):
    X=[r for r in SYS if blocked(r,a)];print(f"  ATR<{a}: n{len(X)} Rs{sum(r['rs'] for r in X):+,.0f} train Rs{sum(r['rs'] for r in X if r['date']<'2025'):+,.0f} test Rs{sum(r['rs'] for r in X if r['date']>='2025'):+,.0f}")
print("ATR (pts) by year avg:",{y:round(sum(ATR[D] for D in ATR if D[:4]==y)/sum(1 for D in ATR if D[:4]==y)) for y in ('2022','2023','2024','2025','2026')})
R3=[r for r in SYS if not blocked(r)]
print("\nRules_2 system:",tot(SYS));print("Rules_3 system:",tot(R3))
M=collections.defaultdict(float)
for r in R3:
    if r['date']>='2026': M[r['date'][:7]]+=r['rs']
print("Rules_3 2026:",' '.join(f"{m[5:]}:{v/1000:+.1f}k" for m,v in sorted(M.items())))
