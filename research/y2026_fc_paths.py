# First candle (live 1-min version): per-trade path after entry - MFE, MAE, SL-then-target, best exits. 2026 vs 2023-25.
import gzip,csv,collections,sys
sys.path.insert(0,'.'); import fc_engine as F
d=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    if D>='2023-01-01' and 555<=int(m)<=929: d[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m),step=1))
rows=[]
for D in sorted(d):
    b=d[D]
    if len(b)<300: continue
    r=F.fc_day(b,step=1)
    if not r or r['state']!='closed': continue
    s=r['side'];e=r['e'];R=r['R'];K=r['K']
    after=[x for x in b if x['m']>=r['em']]
    fav=[(x['h']-e if s>0 else e-x['l'])/R for x in after]; adv=[(e-x['l'] if s>0 else x['h']-e)/R for x in after]
    mfe=max(fav); mae=max(adv)
    hit_sl=next((i for i,a in enumerate(adv) if a>=1),None)
    mfe_before_sl=max(fav[:hit_sl+1]) if hit_sl is not None else mfe
    later=max(fav[hit_sl:]) if hit_sl is not None else None
    rows.append(dict(D=D,mfe=mfe,mae=mae,sl=hit_sl is not None,mfe_b=mfe_before_sl,later=later,R=R/K,
        eod=((after[-1]['c']-e)*s)/R if after else 0))
def stats(nm,X):
    n=len(X);slr=[x for x in X if x['sl']]
    print(f"\n=== {nm}: {n} trades, avg risk {sum(x['R'] for x in X)/n:.1f} pts")
    for k in (1,2,3,4,5):
        print(f"  reached +{k}R before SL: {sum(1 for x in X if x['mfe_b']>=k)/n:5.0%}")
    print(f"  SL hit: {len(slr)} ({len(slr)/n:.0%}) -> after SL, price later went +3R in our direction: {sum(1 for x in slr if x['later']>=3)} | +2R: {sum(1 for x in slr if x['later']>=2)}")
    print(f"  MAE (worst move against, in R) for trades that hit target 3R: avg {sum(x['mae'] for x in X if x['mfe_b']>=3)/max(1,sum(1 for x in X if x['mfe_b']>=3)):.2f}")
    # exit policy simulation in R (before cost)
    for sl_mult in (1,1.5,2):
        for tg in (2,3,4,'eod'):
            tot=0
            for x in X:
                pass
    return
A=[x for x in rows if x['D']>='2026'];B=[x for x in rows if x['D']<'2026']
stats("2026",A); stats("2023-2025",B)
