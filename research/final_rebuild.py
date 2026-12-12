# Rebuild "FINAL" (Pivot Retest PE + Midday Breakout) from the PDF rules, independently, on our 1-min data. No look-ahead.
import gzip,csv,collections
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D].append((int(m),float(o),float(h),float(l),float(c)))
DL=sorted(D for D in M1 if len(M1[D])>=300)
def agg(b,step):
    g=collections.OrderedDict()
    for m,o,h,l,c in b:
        k=555+(m-555)//step*step
        if k in g: x=g[k];x[2]=max(x[2],h);x[3]=min(x[3],l);x[4]=c
        else: g[k]=[k,o,h,l,c]
    return list(g.values())
dly={D:(max(x[2] for x in M1[D]),min(x[3] for x in M1[D]),M1[D][-1][4]) for D in DL}
F15={D:agg(M1[D],15) for D in DL}
# continuous EMA21/55 on 15m closes; store EMA value AFTER each bar's close
e21=e55=None;EMA={}
for D in DL:
    for x in F15[D]:
        c=x[4];e21=c if e21 is None else e21+(c-e21)*2/22;e55=c if e55 is None else e55+(c-e55)*2/56
        EMA[(D,x[0])]=(e21,e55)
def path(b,t0,s,ent,sl,tg,tex):
    for m,o,h,l,c in b:
        if m<t0: continue
        if (s>0 and l<=sl) or (s<0 and h>=sl): return (sl-ent)*s,'SL',m
        if tg and ((s>0 and h>=tg) or (s<0 and l<=tg)): return (tg-ent)*s,'T',m
        if m>=tex: return (o-ent)*s,'Time',m
    return (b[-1][4]-ent)*s,'EOD',b[-1][0]
def pivot(D,x,atr):
    ph,pl,pc=x;P=(ph+pl+pc)/3;f=F15[D];bd=None
    for i in range(1,len(f)):
        z=f[i]
        if z[0]+15>780 and bd is None: return None
        if bd is None:
            if z[0]>=570 and z[4]<P and f[i-1][4]>P: bd=i
            continue
        if z[4]>P+0.1*atr: bd=None; continue
        if z[0]+15>780: return None
        if z[2]>=P-0.05*atr and z[4]<P:
            if i+1>=len(f): return None
            ent=f[i+1][1];sl=max(y[2] for y in f[bd:i+1])+0.05*atr;R=sl-ent
            if R<=0: return None
            return f[i+1][0],-1,ent,sl,ent-R,f[i+1][0]+120
    return None
def midday(D,atr):
    f=F15[D]
    for i in range(1,len(f)):
        z=f[i]
        if z[0]<735: continue
        if z[0]>840 or i+1>=len(f): return None
        hi=max(y[2] for y in f[:i]);lo=min(y[3] for y in f[:i]);a,b=EMA[(D,z[0])]
        s=1 if (z[4]>hi and a>b) else -1 if (z[4]<lo and a<b) else 0
        if s:
            ent=f[i+1][1];dl=min(y[3] for y in f[:i+1]);dh=max(y[2] for y in f[:i+1])
            sl=max(dl,ent-0.4*atr) if s>0 else min(dh,ent+0.4*atr)
            if (ent-sl)*s<=0: return None
            return f[i+1][0],s,ent,sl,None,min(f[i+1][0]+120,915)
    return None
T=[]
for i in range(15,len(DL)):
    D=DL[i]
    trs=[max(dly[DL[j]][0]-dly[DL[j]][1],abs(dly[DL[j]][0]-dly[DL[j-1]][2]),abs(dly[DL[j]][1]-dly[DL[j-1]][2])) for j in range(i-14,i)]
    atr=sum(trs)/14
    cand=[]
    p=pivot(D,dly[DL[i-1]],atr)
    if p: cand.append(('PivRetest',)+p)
    m=midday(D,atr)
    if m: cand.append(('Midday',)+m)
    if not cand: continue
    st,t0,s,ent,sl,tg,tex=min(cand,key=lambda c:c[1])
    r,why,mx=path(M1[D],t0,s,ent,sl,tg,tex)
    T.append(dict(D=D,st=st,t0=t0,s=s,ent=ent,v=r*25000/ent,why=why,tx=mx))
# compare with file
R={(r['date']):r for r in csv.DictReader(open('/mnt/user-data/uploads/6f1bacf4-FINAL_strategy_trades.csv'))}
mine={t['D']:t for t in T}
common=[D for D in mine if D in R]; fdays=[D for D in R if D>=DL[15]]
same=sum(1 for D in common if mine[D]['st']==R[D]['setup'] and f"{mine[D]['t0']//60:02}:{mine[D]['t0']%60:02}"==R[D]['entry_time'])
print(f"my trades {len(T)} | file trades in same period {len(fdays)} | same day {len(common)} | same setup+time {same}")
for C in (2,5):
    for st in ('PivRetest','Midday','ALL'):
        X=[t for t in T if st=='ALL' or t['st']==st];Y=collections.defaultdict(float)
        for t in X: Y[t['D'][:4]]+=t['v']-C
        gp=sum(t['v']-C for t in X if t['v']>C);gl=-sum(t['v']-C for t in X if t['v']<C)
        print(f"cost{C} {st:10} n{len(X):3} win{sum(t['v']>C for t in X)/len(X):4.0%} PF{gp/gl:4.2f} | "+' '.join(f"{y[2:]}:{v:+5.0f}" for y,v in sorted(Y.items())))
import pickle;pickle.dump(T,open('/tmp/final_mine.pkl','wb'))
