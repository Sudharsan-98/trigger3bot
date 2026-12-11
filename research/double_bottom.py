# Double bottom (CE) / double top (PE) + neckline break, 5m, 2023-01..2026-12-11 (Angel native 5m). 25k pts, cost 5.
import gzip,csv,collections,sys
rows=list(csv.reader(gzip.open('/home/claude/trigger3bot/data/nifty5m.csv.gz','rt')))[1:]
F=collections.defaultdict(list)
for d,m,o,h,l,c in rows:
    if d>='2023-01-01' and 555<=int(m)<=925: F[d].append((float(o),float(h),float(l),float(c),int(m)))
DL=sorted(D for D in F if len(F[D])>=60)
def run(tol=10,minneck=25,gapmin=4,gapmax=24,need_hl=False,rr=3,slm='cdl',side=1,first_from=600,last_entry=840):
    T=[]
    for D in DL:
        t=F[D];K=t[0][0]/25000;n=len(t)
        # convert to "bottom" logic for CE; mirror prices for PE
        P=[(o,h,l,c,m) if side>0 else (-o,-l,-h,-c,m) for o,h,l,c,m in t]
        piv=[i for i in range(2,n-2) if P[i][2]<min(P[i-1][2],P[i-2][2]) and P[i][2]<=min(P[i+1][2],P[i+2][2])]
        done=False
        for a in piv:
            if done: break
            for b in piv:
                if b<=a+gapmin-1 or b>a+gapmax: continue
                if P[b][4]<first_from: continue
                if abs(P[a][2]-P[b][2])>tol*K: continue
                lo=min(P[a][2],P[b][2])
                if min(x[2] for x in P[a:b+1])<lo-0.01: continue          # nothing lower between
                if need_hl and min(x[2] for x in P[:a])<lo: pass
                if need_hl and lo<=min(x[2] for x in P[:a+1])-0.01: continue
                neck=max(x[1] for x in P[a:b+1])
                if neck-lo<minneck*K: continue
                for i in range(b+1,min(b+13,n-1)):
                    if P[i][2]<lo: break
                    if P[i][4]>last_entry: break
                    if P[i][3]>neck:
                        ent=P[i+1][0]
                        sl=(P[i][2]-5*K) if slm=='cdl' else (lo-5*K)
                        R=ent-sl
                        if R<10*K or R>60*K: break
                        tg=ent+rr*R;out=None
                        for x in P[i+1:]:
                            if x[2]<=sl: out=-R;break
                            if x[1]>=tg: out=rr*R;break
                            if x[4]>=912: out=x[3]-ent;break
                        if out is None: out=P[-1][3]-ent
                        T.append((D,out/K-5,P[i+1][4]));done=True
                        break
                if done: break
    return T
def show(name,T,monthly=False):
    Y=collections.defaultdict(float);M=collections.OrderedDict()
    for D,v,_ in T: Y[D[:4]]+=v;M.setdefault(D[:7],0);M[D[:7]]+=v
    print(f"{name:44} {len(T):4}tr win{sum(v>0 for _,v,_ in T)/max(1,len(T)):4.0%} avg{sum(v for _,v,_ in T)/max(1,len(T)):+5.1f} total{sum(Y.values()):+6.0f} | "+' '.join(f"{y}:{v:+.0f}" for y,v in sorted(Y.items()))+f" | +months {sum(v>0 for v in M.values())}/{len(M)}")
    return M
for side,nm in ((1,'DOUBLE BOTTOM CE'),(-1,'DOUBLE TOP PE')):
    show(f"{nm} base (SL brk candle, 3R)",run(side=side))
    show(f"{nm} SL below bottoms, 3R",run(side=side,slm='low'))
    show(f"{nm} 2R",run(side=side,rr=2))
    show(f"{nm} higher-low only",run(side=side,need_hl=True))
    show(f"{nm} tol 15",run(side=side,tol=15))
    show(f"{nm} from 9:45",run(side=side,first_from=585))
