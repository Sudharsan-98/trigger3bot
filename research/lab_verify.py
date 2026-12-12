# Independent re-check of NIFTY Strategy Lab top PASS setups on our own 1-min engine (cost 5 pts, same-1m-bar SL&TG -> SL).
import gzip,csv,collections
M1=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D].append((int(m),float(o),float(h),float(l),float(c)))
DL=sorted(D for D in M1 if len(M1[D])>=300)
dly={D:(M1[D][0][1],max(x[2] for x in M1[D]),min(x[3] for x in M1[D]),M1[D][-1][4]) for D in DL}
def agg(b,step,t0=555):
    g=collections.OrderedDict()
    for m,o,h,l,c in b:
        k=t0+(m-t0)//step*step
        if k in g: x=g[k];x[2]=max(x[2],h);x[3]=min(x[3],l);x[4]=c
        else: g[k]=[k,o,h,l,c]
    return list(g.values())
CTX={}
ema=None;closes=[]
for i,D in enumerate(DL):
    o,h,l,c=dly[D]
    if i>=15:
        trs=[max(dly[DL[j]][1]-dly[DL[j]][2],abs(dly[DL[j]][1]-dly[DL[j-1]][3]),abs(dly[DL[j]][2]-dly[DL[j-1]][3])) for j in range(i-14,i)]
        atr=sum(trs)/14
    else: atr=None
    if i>=21:
        pc=dly[DL[i-1]][3];r20=pc/dly[DL[i-21]][3]-1
        reg='up' if r20>0.02 and pc>ema else 'down' if r20<-0.02 and pc<ema else 'range'
        CTX[D]=dict(atr=atr,reg=reg,pdh=dly[DL[i-1]][1],pdl=dly[DL[i-1]][2],pdc=pc)
    ema=c if ema is None else ema+(c-ema)*2/21
def sim(b,em,s,sl,tg,cost=5):
    nx=[x for x in b if x[0]>=em]
    if not nx: return None
    ent=nx[0][1];R=(ent-sl)*s
    if R<=0: return None
    tp=ent+s*tg*R if tg else None;K=ent/25000
    for m,o,h,l,c in nx:
        if (s>0 and l<=sl) or (s<0 and h>=sl): return -R/K-cost,R/K
        if tp and ((s>0 and h>=tp) or (s<0 and l<=tp)): return tg*R/K-cost,R/K
        if m>=912: return (c-ent)*s/K-cost,R/K
    return (nx[-1][4]-ent)*s/K-cost,R/K
def fc_retest(D,fc=15,maxsz=0.3,until=660,side=-1):
    x=CTX[D];b=M1[D];f=agg(b,5);nb=fc//5
    hi=max(z[2] for z in f[:nb]);lo=min(z[3] for z in f[:nb])
    if hi-lo>maxsz*x['atr']: return None
    sd=0
    for z in f[nb:]:
        if z[0]>until: return None
        if sd==0:
            sd=1 if z[4]>hi else -1 if z[4]<lo else 0;continue
        lv=hi if sd==1 else lo
        if (sd==1 and z[4]<lo) or (sd==-1 and z[4]>hi): return None
        if (z[3]<=lv if sd==1 else z[2]>=lv) and (z[4]>lv if sd==1 else z[4]<lv):
            if side and sd!=side: return None
            return z[0]+5,sd,(lo if sd==1 else hi)
    return None
def mid_break(D,a=720,bb=780,maxw=0.7,until=870,stop='range'):
    x=CTX[D]
    if x['reg']!='up': return None
    f=agg(M1[D],5);r=[z for z in f if a<=z[0]<bb]
    hi=max(z[2] for z in r);lo=min(z[3] for z in r)
    if hi-lo>maxw*x['atr']: return None
    for z in f:
        if z[0]<bb: continue
        if z[0]>until: return None
        s=1 if z[4]>hi else -1 if z[4]<lo else 0
        if s==1: return z[0]+5,1,(lo if stop=='range' else (hi+lo)/2)
        if s==-1: return None
    return None
def report(nm,fn,tg,**kw):
    T=[]
    for D in CTX:
        if CTX[D]['atr'] is None: continue
        e=fn(D,**kw)
        if not e: continue
        r=sim(M1[D],e[0],e[1],e[2],tg)
        if r: T.append((D,r[0],r[1]))
    if not T: print(nm,'none');return
    Y=collections.defaultdict(float)
    for D,v,_ in T: Y[D[:4]]+=v
    gp=sum(v for _,v,_ in T if v>0);gl=-sum(v for _,v,_ in T if v<0)
    print(f"{nm:44} n{len(T):3} win{sum(v>0 for _,v,_ in T)/len(T):4.0%} PF{gp/max(gl,1):4.2f} avg{sum(v for _,v,_ in T)/len(T):+6.1f} R{sum(r for *_,r in T)/len(T):4.0f} | "+' '.join(f"{y[2:]}:{v:+5.0f}" for y,v in sorted(Y.items())))
print("== first candle 15m retest SHORT (lab #1)")
for tg in (None,3,2):
    for until in (660,780):
        report(f"fc15 sz0.3 short tg{tg} until{until//60}:{until%60:02}",fc_retest,tg,until=until)
print("== neighbours")
for fc in (10,15,20,30):
    for sz in (0.3,0.45,0.6):
        report(f"fc{fc} sz{sz} short eod",fc_retest,None,fc=fc,maxsz=sz)
report("fc15 sz0.3 LONG eod",fc_retest,None,side=1)
print("== midday break, up regime, long (lab #3)")
for a in (690,720):
    for mw in (0.4,0.7):
        for st in ('range','mid'):
            report(f"mid {a//60}:{a%60:02}-13:00 maxw{mw} stop{st} eod",mid_break,None,a=a,maxw=mw,stop=st)

# ---- combine fc15 short (eod, until 11:00) with PDH bot in rupees, 1 lot
import pickle
T={}
for D in CTX:
    if CTX[D]['atr'] is None: continue
    e=fc_retest(D)
    if e:
        r=sim(M1[D],e[0],e[1],e[2],None)
        if r: T[D]=(r[0]*0.65*65,e[0])
B=pickle.load(open('/tmp/bot_idx.pkl','rb'))['nifty']
bot=collections.defaultdict(float)
for t in B: bot[t['D']]+=t['rs']
fc={D:v for D,(v,_) in T.items() if D>='2023-10'}
days=sorted(set(fc)|set(bot))
def dd(s):
    eq=pk=d=0
    for v in s: eq+=v;pk=max(pk,eq);d=min(d,eq-pk)
    return d
print(f"\n2023-10..: PDH Rs{sum(bot.values()):+,.0f} DD{dd([bot.get(D,0) for D in days]):,.0f} | FC15short Rs{sum(fc.values()):+,.0f} ({len(fc)}tr) DD{dd([fc.get(D,0) for D in days]):,.0f} | BOTH Rs{sum(bot.values())+sum(fc.values()):+,.0f} DD{dd([bot.get(D,0)+fc.get(D,0) for D in days]):,.0f}")
ov=[fc[D] for D in fc if D in bot];print("FC days also PDH trade:",len(ov),f"Rs{sum(ov):+,.0f}")
M=collections.defaultdict(float)
for D,v in fc.items(): M[D[:7]]+=v
print("FC months+",sum(v>0 for v in M.values()),"/",len(M))
for D in sorted(T)[-8:]: print(D,round(T[D][0]),f"entry {T[D][1]//60}:{T[D][1]%60:02}")
