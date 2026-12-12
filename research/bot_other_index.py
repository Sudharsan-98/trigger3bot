# Current PDH bot engine (pdh_engine, unchanged) on NIFTY / BANKNIFTY / SENSEX 3m (Angel, Sep-2022 ->). Monthly Rs, 1-lot base x engine lots.
import gzip,csv,collections,sys
sys.path.insert(0,'/home/claude/trigger3bot'); import pdh_engine as E
LOT={'nifty':65,'banknifty':30,'sensex':20};DELTA=0.7
def load(f):
    d=collections.defaultdict(list)
    for D,m,o,h,l,c in list(csv.reader(gzip.open(f,'rt')))[1:]:
        if 555<=int(m)<=929: d[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m)))
    return {k:v for k,v in d.items() if len(v)>=100}
OUT={}
for name in sys.argv[1:]:
    days=load(f'data/{name}3m.csv.gz');DL=sorted(days)
    E._SHADOW.clear() if hasattr(E,'_SHADOW') else None
    T=[]
    for mo in sorted({D[:7] for D in DL}):
        if mo<'2023-10': continue        # need 12 months history for the adaptive rule
        tr,_,_=E.run_month(days,DL,mo)
        for t in tr:
            if t.get('open'): continue
            pts=t['pts']/2/t['k']*t['k']              # index pts (engine pts are doubled)
            idx_pts=t['pts']/2 - E.COST_PTS*t['k']    # index points after cost (cost scaled to price)
            T.append(dict(D=t['D'],em=t['em'],s=t['side'],nm=t['nm'],lots=t.get('lots',1),
                          rs=idx_pts*DELTA*LOT[name]*t.get('lots',1),n25=(t['pts']/t['k']-2*E.COST_PTS)/2*t.get('lots',1)))
    OUT[name]=T
    Y=collections.defaultdict(float)
    for t in T: Y[t['D'][:4]]+=t['rs']
    print(f"{name:9} {len(T)}tr  Rs{sum(t['rs'] for t in T):+,.0f} | "+' '.join(f"{y}:{v:+,.0f}" for y,v in sorted(Y.items()))+f" | 25k-pts {sum(t['n25'] for t in T):+.0f}")
import pickle;pickle.dump(OUT,open('/tmp/bot_idx.pkl','wb'))
