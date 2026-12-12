# 1-min realistic tests (2023-2026):  A) same direction, entry at old SL level (deeper retest)
#                                      B) failed-break reversal: price breaks old SL level -> trade opposite
import gzip,csv,collections,sys
sys.path.insert(0,'/home/claude/trigger3bot'); import fc_engine as F
def load(f):
    d=collections.defaultdict(list)
    for D,m,o,h,l,c in list(csv.reader(gzip.open(f,'rt')))[1:]:
        if D>='2023-01-01' and 555<=int(m)<=929: d[D].append(dict(o=float(o),h=float(h),l=float(l),c=float(c),m=int(m),step=1))
    return d
def setup(b):
    f5=[x for x in F.five(b) if x['end']>=x['m']+5]
    if len(f5)<3 or f5[0]['m']!=555: return None
    fi=f5[0];H,L=fi['h'],fi['l'];K=fi['o']/25000;col=1 if fi['c']>fi['o'] else -1 if fi['c']<fi['o'] else 0
    for x in f5[1:3]:
        if x['c']>H: s=1;break
        if x['c']<L: s=-1;break
    else: return None
    if s!=col: return None
    return s,(H if s>0 else L),K,x['m']+5
def sim(b,i0,s,ent,sl,tg,K,fillbar_tg=False):
    R=(ent-sl)*s
    for j in range(i0,len(b)):
        x=b[j]
        if (s>0 and x['l']<=sl) or (s<0 and x['h']>=sl): return -R/K-5
        if (j>i0 or fillbar_tg) and ((s>0 and x['h']>=tg) or (s<0 and x['l']<=tg)): return (tg-ent)*s/K-5
        if x['m']>=912: return (x['c']-ent)*s/K-5
    return (b[-1]['c']-ent)*s/K-5
def A(b,deep=5,stop=20,rr=3,wait=30):
    st=setup(b)
    if not st: return None
    s,lv,K,t0=st;e=lv-s*deep*K;sl=lv-s*stop*K
    for i,x in enumerate(b):
        if x['m']<t0: continue
        if x['m']>=t0+wait: return None
        if (s>0 and x['l']<=e) or (s<0 and x['h']>=e):
            ent=e if ((s>0 and x['o']>e) or (s<0 and x['o']<e)) else x['o']
            if (ent-sl)*s<5*K: return None
            return sim(b,i,s,ent,ent+s*rr*(ent-sl)*s*0+sl if False else sl,ent+s*rr*(ent-sl)*s,K)
    return None
def B(b,buf=5,rr=2,wait=30,slmode='ext'):
    st=setup(b)
    if not st: return None
    s,lv,K,t0=st;trig=lv-s*buf*K;ext=lv
    for i,x in enumerate(b):
        if x['m']<t0-5: continue
        ext=max(ext,x['h']) if s>0 else min(ext,x['l'])
        if x['m']<t0: continue
        if x['m']>=t0+wait: return None
        if (s>0 and x['l']<=trig) or (s<0 and x['h']>=trig):
            ent=trig if ((s>0 and x['o']>trig) or (s<0 and x['o']<trig)) else x['o']
            ss=-s                                   # reverse
            sl=(ext+3*K) if (slmode=='ext' and s>0) else (ext-3*K) if slmode=='ext' else lv+s*15*K
            R=(ent-sl)*ss
            if R<8*K or R>60*K: return None
            return sim(b,i+1,ss,b[i+1]['o'] if i+1<len(b) else ent,sl,ent+ss*rr*R,K)
    return None
def show(nm,fn,d):
    T=[];Y=collections.defaultdict(float)
    for D in sorted(d):
        if len(d[D])<300: continue
        v=fn(d[D])
        if v is not None: T.append(v);Y[D[:4]]+=v
    if not T: print(nm,'none');return
    print(f"{nm:46} {len(T):3}tr win{sum(x>0 for x in T)/len(T):4.0%} avg{sum(T)/len(T):+5.1f} total{sum(T):+6.0f} | "+' '.join(f"{y}:{v:+.0f}" for y,v in sorted(Y.items())))
for name,f in (('NIFTY','/tmp/n1m.csv.gz'),('BANKNIFTY','/tmp/bn1m.csv.gz')):
    d=load(f)
    for deep,stop in ((5,20),(5,25),(10,25)):
        show(f"{name} A same dir @lv-{deep}, SL lv-{stop}, 3R",lambda b:A(b,deep,stop),d)
    for rr in (2,3):
        for slm in ('ext','lv'):
            show(f"{name} B reverse at SL lvl, SL={slm}, {rr}R",lambda b:B(b,5,rr,30,slm),d)
