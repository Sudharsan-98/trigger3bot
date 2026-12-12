import collections,csv,pickle
exec(open('research/final_rebuild.py').read().split('T=[]')[0])
F=[r for r in csv.DictReader(open('/mnt/user-data/uploads/a207cc22-VWAP_reclaim_CE_trades.csv'))]
fd={r['date']:r for r in F}
ATR={}
for i in range(15,len(DL)):
    D=DL[i];ATR[D]=sum(max(dly[DL[j]][0]-dly[DL[j]][1],abs(dly[DL[j]][0]-dly[DL[j-1]][2]),abs(dly[DL[j]][1]-dly[DL[j-1]][2])) for j in range(i-14,i))/14
def vr(D,n,start,until,side_only=1):
    f=F15[D];atr=ATR[D];cum=0;avg=[]
    for k,z in enumerate(f):
        cum+=(z[2]+z[3]+z[4])/3;avg.append(cum/(k+1))
    for k in range(n+1,len(f)-1):
        z=f[k]
        if z[0]<start: continue
        if z[0]>until: return None
        if all(f[j][4]<avg[j] for j in range(k-n,k)) and z[4]>avg[k] and z[4]>f[k-1][2]:
            return f[k+1][0],1,min(y[3] for y in f[max(0,k-5):k+1])-0.05*atr
    return None
def walk(b,t0,s,ent,sl,tg):
    for m,o,h,l,c in b:
        if m<t0: continue
        if (s>0 and l<=sl) or (s<0 and h>=sl): return sl,'SL'
        if tg and ((s>0 and h>=tg) or (s<0 and l<=tg)): return tg,'Target'
        if m>=912: return c,'EOD'
    return b[-1][4],'EOD'
best=None
for n in (4,8,12):
  for st in (630,660):
    for un in (810,870):
      for tg in (1,1.5,2,None):
        T=[]
        for D in ATR:
            e=vr(D,n,st,un)
            if not e: continue
            ent=[x for x in M1[D] if x[0]>=e[0]][0][1];R=ent-e[2]
            if R<=0: continue
            px,why=walk(M1[D],e[0],1,ent,e[2],ent+tg*R if tg else None)
            T.append((D,px-ent-5))
        Y=collections.defaultdict(float)
        for D,v in T: Y[D[:4]]+=v
        gp=sum(v for _,v in T if v>0);gl=-sum(v for _,v in T if v<0);m=len({D for D,_ in T}&set(fd))
        print(f"n{n} start{st//60}:{st%60:02} until{un//60}:{un%60:02} tg{tg}: n{len(T):3} match{m:3} win{sum(v>0 for _,v in T)/len(T):4.0%} PF{gp/gl:4.2f} | "+' '.join(f"{y[2:]}:{v:+5.0f}" for y,v in sorted(Y.items())))

print("\n== re-sim file trades on our 1m")
hm=lambda s:int(s[:2])*60+int(s[3:])
tot_f=tot_m=0;bad=0;mism=0
for r in F:
    D=r['date']
    if D not in M1: continue
    t0=hm(r['entry_time']);e1=[x for x in M1[D] if x[0]>=t0]
    if abs(e1[0][1]-float(r['entry']))>3: mism+=1
    px,why=walk(M1[D],t0,1,float(r['entry']),float(r['sl']),float(r['target']))
    v=px-float(r['entry']);tot_f+=float(r['points']);tot_m+=v
    if abs(v-float(r['points']))>10: bad+=1
print(f"trades {len(F)} entry mismatch {mism} | file pts {tot_f:+.0f} vs 1m re-sim {tot_m:+.0f} | big diffs {bad}")
# what filter? compare my n4/until14:30/tg1 set: in-file vs not-in-file, by regime/daytype
T=[]
for D in ATR:
    e=vr(D,4,630,870)
    if not e: continue
    ent=[x for x in M1[D] if x[0]>=e[0]][0][1];R=ent-e[2]
    if R<=0: continue
    px,why=walk(M1[D],e[0],1,ent,e[2],ent+R)
    T.append((D,px-ent-5,e[0]))
inn=[t for t in T if t[0] in fd];out=[t for t in T if t[0] not in fd]
print("in file:",len(inn),round(sum(v for _,v,_ in inn)),"| not in file:",len(out),round(sum(v for _,v,_ in out)))
same_t=sum(1 for D,v,t in inn if f"{t//60:02}:{t%60:02}"==fd[D]['entry_time']);print("same entry time:",same_t)

print("\n== which feature selects the file's trades?")
exec(open('research/lab_verify.py').read().split('def sim(')[0].split("M1=collections.defaultdict(list)")[0])
# regime as lab: from daily closes
cl=[dly[D][2] for D in DL];ema=None;REG={}
for i,D in enumerate(DL):
    if i>=21 and ema is not None:
        pc=cl[i-1];r20=pc/cl[i-21]-1
        REG[D]='up' if r20>0.02 and pc>ema else 'down' if r20<-0.02 and pc<ema else 'range'
    ema=cl[i] if ema is None else ema+(cl[i]-ema)*2/21
feat=collections.defaultdict(lambda:[0,0])
for D,v,t in T:
    i=DL.index(D);f=F15[D];k=[j for j,z in enumerate(f) if z[0]+15==t][0]
    a,b=EMA[(D,f[k][0])]
    fs={'reg_'+REG.get(D,'?'):1,'ema_up':a>b,'above_open':f[k][4]>f[0][1],'gap_up':f[0][1]>dly[DL[i-1]][2],'above_pdc':f[k][4]>dly[DL[i-1]][2]}
    for nm,val in fs.items():
        if val: feat[nm][0 if D in fd else 1]+=1
for nm,(a,b) in sorted(feat.items()): print(f"{nm:12} in-file {a:3}/127  not-in-file {b:3}/280")

print("\n== outcome split")
import statistics
for lab,X in (("in file",inn),("not in file",out)):
    w=sum(v>0 for _,v,_ in X)/len(X)
    Rs=[]
    for D,v,t in X:
        e=vr(D,4,630,870);ent=[x for x in M1[D] if x[0]>=e[0]][0][1];Rs.append((ent-e[2])/(ent/25000))
    print(f"{lab}: win {w:.0%} avg {sum(v for _,v,_ in X)/len(X):+.1f} medianR {statistics.median(Rs):.0f} | entry hour:",collections.Counter(t//60 for _,_,t in X))
# overlap with my other 5 setups' trades (open at the time)?
A=list(csv.DictReader(open('/home/claude/all_trades.csv')))
def busy(D,t):
    for r in A:
        if r['date']!=D: continue
        a=hm(r['entry_time']);b=hm(r['exit_time'])
        if a<=t<b: return True
    return False
def anytrade(D): return any(r['date']==D for r in A)
for lab,X in (("in file",inn),("not in file",out)):
    print(lab,"other trade open at entry:",sum(busy(D,t) for D,_,t in X),"| any other trade that day:",sum(anytrade(D) for D,_,_ in X),"/",len(X))

print("\n== rule test: VWAP CE only when none of the 5 setups has a trade open at entry")
for st in (630,660):
  for tg in (1,1.5,None):
    X=[]
    for D in ATR:
        e=vr(D,4,st,870)
        if not e or busy(D,e[0]): continue
        ent=[x for x in M1[D] if x[0]>=e[0]][0][1];R=ent-e[2]
        if R<=0: continue
        px,_=walk(M1[D],e[0],1,ent,e[2],ent+tg*R if tg else None);X.append((D,px-ent-5))
    Y=collections.defaultdict(float)
    for D,v in X: Y[D[:4]]+=v
    gp=sum(v for _,v in X if v>0);gl=-sum(v for _,v in X if v<0)
    print(f"start{st//60}:{st%60:02} tg{tg}: n{len(X)} win{sum(v>0 for _,v in X)/len(X):.0%} PF{gp/gl:.2f} | "+' '.join(f"{y[2:]}:{v:+.0f}" for y,v in sorted(Y.items())))
print("== and the opposite: only when another trade IS open")
X=[]
for D in ATR:
    e=vr(D,4,660,870)
    if not e or not busy(D,e[0]): continue
    ent=[x for x in M1[D] if x[0]>=e[0]][0][1];R=ent-e[2]
    px,_=walk(M1[D],e[0],1,ent,e[2],ent+R);X.append((D,px-ent-5))
print(len(X),round(sum(v for _,v in X)))
