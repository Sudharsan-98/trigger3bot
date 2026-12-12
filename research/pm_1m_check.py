# Afternoon momentum on 1-MIN data 2023-2026: at 13:00 if last 60 min moved >X (25k pts) -> same side at 13:00 open, SL half move, hold 15:12.
import gzip,csv,collections
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    if D>='2023-01-01': M1[D].append((int(m),float(o),float(h),float(l),float(c)))
def run(X,maxR=70,T0=780):
    out=[]
    for D in sorted(M1):
        b=M1[D]
        if len(b)<300: continue
        K=b[0][1]/25000
        pre=[x for x in b if x[0]<T0];pre1=[x for x in b if x[0]<T0-60]
        if not pre or not pre1: continue
        s0=pre[-1][4];s1=pre1[-1][4];mv=(s0-s1)/K
        if abs(mv)<X: continue
        s=1 if mv>0 else -1
        nx=[x for x in b if x[0]>=T0]
        if not nx: continue
        ent=nx[0][1];sl=ent-s*abs(s0-s1)/2;R=(ent-sl)*s
        if R<10*K or R>maxR*K: continue
        r=None
        for m,o,h,l,c in nx:
            if (s>0 and l<=sl) or (s<0 and h>=sl): r=-R;break
            if m>=912: r=(c-ent)*s;break
        if r is None: r=(nx[-1][4]-ent)*s
        out.append((D,r/K-5))
    return out
for X in (40,60,80):
    for mr in (70,90):
        T=run(X,mr);Y=collections.defaultdict(float)
        for D,v in T: Y[D[:4]]+=v
        print(f"PM 1-min >{X} maxR{mr}: {len(T)}tr win{sum(v>0 for _,v in T)/len(T):.0%} avg{sum(v for _,v in T)/len(T):+.1f} total{sum(v for _,v in T):+.0f} | "+' '.join(f"{y}:{v:+.0f}" for y,v in sorted(Y.items())))
