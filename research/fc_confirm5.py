# Live-safe variant: wait for a COMPLETED 5-min candle that touched the retest zone without hitting SL,
# enter at the next 5-min open (= what a live bot can do), same SL level, target 3R from the actual entry.
import gzip,csv,collections,sys
sys.path.insert(0,'/home/claude/trigger3bot'); import fc_engine as F
def load(f,step):
    d=collections.defaultdict(list)
    for D,m,o,h,l,c in list(csv.reader(gzip.open(f,'rt')))[1:]:
        if D>='2023-01-01' and 555<=int(m)<=929: d[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m),step=step))
    return d
def fc5c(b1,maxR=60,rr=3):
    f5=[x for x in F.five(b1) if x['end']>=x['m']+5]
    if len(f5)<4 or f5[0]['m']!=555: return None
    first=f5[0];H,L=first['h'],first['l'];K=first['o']/25000;col=1 if first['c']>first['o'] else -1 if first['c']<first['o'] else 0
    brk=None
    for x in f5[1:3]:
        if x['c']>H: brk=(1,x);break
        if x['c']<L: brk=(-1,x);break
    if not brk or brk[0]!=col: return None
    s,bx=brk;lv=H if s>0 else L;sl=lv-s*F.BUF*K;z=lv+s*F.ZONE*K
    start=bx['m']+5;end=start+F.WAIT
    for j,x in enumerate(f5):
        if x['m']<start: continue
        if x['m']>=end: return None
        if (s>0 and x['l']<=sl) or (s<0 and x['h']>=sl): return None
        if (s>0 and x['l']<=z) or (s<0 and x['h']>=z):
            em=x['m']+5
            nxt=[y for y in b1 if y['m']>=em]
            if not nxt: return None
            ent=nxt[0]['o'];R=(ent-sl)*s
            if R<F.MIN_R*K or R>maxR*K: return None
            t2=ent+s*rr*R
            for y in nxt:
                if (s>0 and y['l']<=sl) or (s<0 and y['h']>=sl): return -R/K-5
                if (s>0 and y['h']>=t2) or (s<0 and y['l']<=t2): return rr*R/K-5
                if y['m']>=F.EOD: return (y['c']-ent)*s/K-5
            return (b1[-1]['c']-ent)*s/K-5
    return None
for name,f1 in [a.split('=') for a in sys.argv[1:]]:
    d=load(f1,1)
    for maxR,rr in ((60,3),(45,3),(60,2)):
        T=[];Y=collections.defaultdict(float)
        for D in sorted(d):
            if len(d[D])<300: continue
            v=fc5c(d[D],maxR,rr)
            if v is not None: T.append(v);Y[D[:4]]+=v
        print(f"{name} 5m-confirmed entry maxR{maxR} {rr}R: {len(T)}tr win{sum(x>0 for x in T)/len(T):.0%} avg{sum(T)/len(T):+.1f} total{sum(T):+.0f} | "+' '.join(f"{y}:{v:+.0f}" for y,v in sorted(Y.items())))
