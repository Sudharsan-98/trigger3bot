import io,contextlib,collections
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open('research/rules3_check.py').read(),g)
SYS,REG,tot,DL,dly=g['SYS'],g['REG'],g['tot'],g['DL'],g['dly']
cl=[dly[D][2] for D in DL]
def reg_k(th):
    ema=None;R={}
    for i,D in enumerate(DL):
        if i>=21: pc=cl[i-1];r=pc/cl[i-21]-1;R[D]='up' if r>th and pc>ema else 'down' if r<-th and pc<ema else 'range'
        ema=cl[i] if ema is None else ema+(cl[i]-ema)*2/21
    return R
def show(nm,X):
    Y=collections.defaultdict(float)
    for r in X: Y[r['date'][:4]]+=r['rs']
    print(f"  {nm:38} n{len(X):3} win{sum(r['net']>0 for r in X)/max(1,len(X)):.0%} Rs{sum(r['rs'] for r in X):+8,.0f} | "+' '.join(f"{y[2:]}:{v/1000:+.0f}k" for y,v in sorted(Y.items())))
for th in (0.015,0.02,0.025):
    R=reg_k(th);print(f"regime threshold {th:.1%}")
    show("CloseLoc CE blocked (down)",[r for r in SYS if r['setup']=='Close Location' and r['side']=='CE' and R.get(r['date'])=='down'])
    show("Expiry CE blocked (range/down)",[r for r in SYS if r['setup']=='Expiry Momentum' and r['side']=='CE' and R.get(r['date'])!='up'])
    show("Expiry CE kept (up)",[r for r in SYS if r['setup']=='Expiry Momentum' and r['side']=='CE' and R.get(r['date'])=='up'])
def blk(r,R):
    return (r['setup']=='Close Location' and r['side']=='CE' and R.get(r['date'])=='down') or (r['setup']=='Expiry Momentum' and r['side']=='CE' and R.get(r['date'])!='up')
R=reg_k(0.02);R4=[r for r in SYS if not blk(r,R)]
print("\nRules_2 system:",tot(SYS));print("Rules_4 system:",tot(R4))
M=collections.defaultdict(float)
for r in R4:
    if r['date']>='2026': M[r['date'][:7]]+=r['rs']
print("Rules_4 2026:",' '.join(f"{m[5:]}:{v/1000:+.1f}k" for m,v in sorted(M.items())))
EO=[r for r in SYS if not (r['setup']=='Expiry Momentum' and r['side']=='CE' and R.get(r['date'])!='up')]
CO=[r for r in SYS if not (r['setup']=='Close Location' and r['side']=='CE' and R.get(r['date'])=='down')]
print("only Expiry CE filter:",tot(EO));print("only CloseLoc CE filter:",tot(CO))
