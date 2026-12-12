# Entry at 5-min CLOSE (market) for several signal types; SL = signal candle extreme +-3; path on 1-min. Net pts (25k) after cost 5.
import gzip,csv,collections
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    if D>='2022-12-01' and 555<=int(m)<=929: M1[D].append((int(m),float(o),float(h),float(l),float(c)))
DL=sorted(D for D in M1 if len(M1[D])>=300)
def five(b):
    g=collections.OrderedDict()
    for m,o,h,l,c in b:
        k=555+(m-555)//5*5
        if k in g: x=g[k];x[2]=max(x[2],h);x[3]=min(x[3],l);x[4]=c
        else: g[k]=[k,o,h,l,c]
    return list(g.values())
def path(b,em,s,ent,sl,rr,K):
    R=(ent-sl)*s
    if R<8*K or R>60*K: return None
    tg=ent+s*rr*R
    for m,o,h,l,c in b:
        if m<em: continue
        if (s>0 and l<=sl) or (s<0 and h>=sl): return -R/K-5
        if (s>0 and h>=tg) or (s<0 and l<=tg): return rr*R/K-5
        if m>=912: return (c-ent)*s/K-5
    return None
SIG={}
def sigs(i,D):
    b=M1[D];p=M1[DL[i-1]];f=five(b);K=b[0][1]/25000
    pdh=max(x[2] for x in p);pdl=min(x[3] for x in p)
    H5,L5=f[0][2],f[0][3]
    o15=[x for x in f if x[0]<570];H15=max(x[2] for x in o15);L15=min(x[3] for x in o15)
    h1=[x for x in f if x[0]<615];H1=max(x[2] for x in h1);L1=min(x[3] for x in h1)
    out=collections.defaultdict(list)
    done=set()
    for j in range(1,len(f)):
        x=f[j];m=x[0];em=m+5
        if m>840: break
        def add(nm,s,sl):
            if nm in done: return
            done.add(nm);out[nm].append((em,s,x[4],sl))
        if m<=565:
            if x[4]>H5: add('A first-5m break (close)',1,x[3]-3*K)
            elif x[4]<L5: add('A first-5m break (close)',-1,x[2]+3*K)
        if m>=570 and m<=660:
            if x[4]>H15: add('B 15m-range break',1,x[3]-3*K)
            elif x[4]<L15: add('B 15m-range break',-1,x[2]+3*K)
        if m>=615:
            if x[4]>H1: add('C 1hr-range break',1,x[3]-3*K)
            elif x[4]<L1: add('C 1hr-range break',-1,x[2]+3*K)
        if x[4]>pdh and f[j-1][4]<=pdh: add('D PDH/PDL break',1,x[3]-3*K)
        if x[4]<pdl and f[j-1][4]>=pdl: add('D PDH/PDL break',-1,x[2]+3*K)
        if x[2]>pdh and x[4]<pdh and x[4]<x[1]: add('E PDH/PDL rejection (wick)',-1,x[2]+3*K)
        if x[3]<pdl and x[4]>pdl and x[4]>x[1]: add('E PDH/PDL rejection (wick)',1,x[3]-3*K)
        if m>=600 and x[2]>H1 and x[4]<H1 and x[4]<x[1]: add('F 1hr-high/low rejection',-1,x[2]+3*K)
        if m>=600 and x[3]<L1 and x[4]>L1 and x[4]>x[1]: add('F 1hr-high/low rejection',1,x[3]-3*K)
    return out
R=collections.defaultdict(lambda:collections.defaultdict(list))
for i,D in enumerate(DL):
    if D<'2023-01-01': continue
    b=M1[D];K=b[0][1]/25000
    for nm,lst in sigs(i,D).items():
        for em,s,ent,sl in lst:
            for rr in (1,2,3):
                v=path(b,em,s,ent,sl,rr,K)
                if v is not None: R[(nm,rr)]['26' if D>='2026' else '23-25'].append(v)
print("signal (entry at 5m close, SL candle extreme) | target | 2023-25: n win% avg | 2026: n win% avg")
for (nm,rr),dd in sorted(R.items()):
    a,b=dd['23-25'],dd['26']
    f=lambda X:f"{len(X):4} {sum(v>0 for v in X)/max(1,len(X)):4.0%} {sum(X)/max(1,len(X)):+5.1f}"
    flag=' <==' if (a and b and sum(a)/len(a)>1 and sum(b)/len(b)>1) else ''
    print(f"{nm:34} {rr}R | {f(a)} | {f(b)}{flag}")
