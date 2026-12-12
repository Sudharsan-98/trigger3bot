# Midday momentum re-check 2022-09..2026-12 on 1-min, alone and with PDH bot (rupees, 1 lot), with drawdown & months.
import gzip,csv,collections,pickle
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/bn1m.csv.gz','rt')))[1:]:
    M1[D].append((int(m),float(o),float(h),float(l),float(c)))
def run(X=80,maxR=90,T0=780):
    out={}
    for D in sorted(M1):
        b=M1[D]
        if len(b)<300: continue
        K=b[0][1]/25000
        pre=[x for x in b if x[0]<T0];pre1=[x for x in b if x[0]<T0-60]
        if not pre or not pre1: continue
        s0=pre[-1][4];s1=pre1[-1][4];mv=(s0-s1)/K
        if abs(mv)<X: continue
        s=1 if mv>0 else -1
        nx=[x for x in b if x[0]>=T0];ent=nx[0][1];sl=ent-s*abs(s0-s1)/2;R=(ent-sl)*s
        if R<10*K or R>maxR*K: continue
        r=None
        for m,o,h,l,c in nx:
            if (s>0 and l<=sl) or (s<0 and h>=sl): r=-R;break
            if m>=912: r=(c-ent)*s;break
        if r is None: r=(nx[-1][4]-ent)*s
        out[D]=r/K-5
    return out
RS=0.65*65
for X in (60,70,80,90,100):
    T=run(X);Y=collections.defaultdict(float)
    for D,v in T.items(): Y[D[:4]]+=v
    print(f">{X}: {len(T)}tr win{sum(v>0 for v in T.values())/len(T):.0%} | "+' '.join(f"{y[2:]}:{v:+.0f}" for y,v in sorted(Y.items())))

