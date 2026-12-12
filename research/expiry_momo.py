# Expiry Momentum (user rule): weekly expiry day only; 12:55 5m close vs open > thr*ATR and same side of day-average -> 13:00 open entry; SL 0.2ATR; exit 15:15.
import datetime,collections,csv,pickle
exec(open('research/v2_filters.py').read().split("print(f\"filters drop")[0])   # M1,DL,dly,ATR,A,skip,P0,...
DS=set(DL)
def expiry_days():
    E=set()
    d=datetime.date(2022,9,1)
    while d<=datetime.date(2026,12,11):
        wd=3 if d<datetime.date(2025,9,1) else 1
        if d.weekday()==wd:
            x=d
            while x.isoformat() not in DS and x>d-datetime.timedelta(days=4): x-=datetime.timedelta(days=1)
            if x.isoformat() in DS: E.add(x.isoformat())
        d+=datetime.timedelta(days=1)
    return E
EXP=expiry_days()
def run(thr=0.2,T=780,slk=0.2,ex=915,days=EXP):
    out=[]
    for D in sorted(days):
        if D not in ATR: continue
        b=M1[D];atr=ATR[D];o=b[0][1]
        f=[x for x in agg(b,5) if x[0]<T]
        if not f: continue
        cum=0
        for k,z in enumerate(f): cum+=(z[2]+z[3]+z[4])/3
        avg=cum/len(f);c=f[-1][4];mv=c-o
        s=1 if (mv>thr*atr and c>avg) else -1 if (mv<-thr*atr and c<avg) else 0
        if not s: continue
        nx=[x for x in b if x[0]>=T];ent=nx[0][1];sl=ent-s*slk*atr;px=None
        for m,o1,h,l,c1 in nx:
            if (s>0 and l<=sl) or (s<0 and h>=sl): px=sl;why='SL';break
            if m>=ex: px=o1;why='Time';break
        if px is None: px=nx[-1][4];why='EOD'
        out.append(dict(date=D,setup='Expiry Momentum',side='CE' if s>0 else 'PE',entry_time=f"{T//60:02}:{T%60:02}",net=(px-ent)*s-5,rs=((px-ent)*s-5)*0.65*65,why=why))
    return out
def line(nm,X):
    Y=collections.defaultdict(float)
    for r in X: Y[r['date'][:4]]+=r['net']
    gp=sum(r['net'] for r in X if r['net']>0);gl=-sum(r['net'] for r in X if r['net']<0)
    print(f"{nm:34} n{len(X):3} win{sum(r['net']>0 for r in X)/max(len(X),1):4.0%} PF{gp/max(gl,1):4.2f} | "+' '.join(f"{y[2:]}:{v:+5.0f}" for y,v in sorted(Y.items())))
print("expiry days:",len(EXP))
X=run();line("RULE thr0.2 13:00 SL0.2",X)
for thr in (0.15,0.25,0.3): line(f"thr{thr}",run(thr=thr))
for T in (750,810): line(f"time {T//60}:{T%60:02}",run(T=T))
for sk in (0.15,0.3): line(f"SL {sk}",run(slk=sk))
nonexp=set(DL)-EXP
line("SAME RULE on NON-expiry days",run(days=nonexp))
pickle.dump(X,open('/tmp/expmomo.pkl','wb'))
# combo with NEW v2
NEW=K+VW
print("\nNEW v2      ",tot(NEW));print("NEW + ExpMom",tot(NEW+X))
M=collections.defaultdict(float)
for r in X:
    if r['date']>='2026': M[r['date'][:7]]+=r['rs']
print("ExpMom 2026 monthly:",{m[5:]:round(v) for m,v in sorted(M.items())})
both=sum(1 for r in X if any(a['date']==r['date'] and hm(a['entry_time'])<=780 for a in NEW));print("exp days with other trade open/earlier:",both,"of",len(X))
