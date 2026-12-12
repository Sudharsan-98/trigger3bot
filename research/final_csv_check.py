import csv,gzip,collections,datetime
M1=collections.defaultdict(dict)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]:
    M1[D][int(m)]=(float(o),float(h),float(l),float(c))
R=list(csv.DictReader(open('/mnt/user-data/uploads/6f1bacf4-FINAL_strategy_trades.csv')))
hm=lambda s:int(s[:2])*60+int(s[3:])
Y=collections.defaultdict(lambda:collections.defaultdict(float));N=collections.Counter()
for r in R: Y[r['setup']][r['date'][:4]]+=float(r['points']);N[r['setup']]+=1
for s in Y: print(s,N[s],"trades",{y:round(v) for y,v in sorted(Y[s].items())},"total",round(sum(Y[s].values())))
wk=[r['date'] for r in R if datetime.date.fromisoformat(r['date']).weekday()>=5];print("weekend dates:",wk)
# re-sim on our 1-min
diff=collections.defaultdict(list);mism=0;miss=0;rows=[]
for r in R:
    D=r['date']
    if D not in M1: miss+=1;continue
    b=M1[D];t0=hm(r['entry_time']);s=1 if r['buy']=='CE' else -1
    if t0 not in b: miss+=1;continue
    ent=b[t0][0];pe=float(r['entry']);sl=float(r['sl']);tg=float(r['target']) if r['target'] else None
    if abs(ent-pe)>3: mism+=1
    tex=hm(r['exit_time']) if r['exit_reason']=='Time' else 915
    out=None
    for m in range(t0,931):
        if m not in b: continue
        o,h,l,c=b[m]
        if (s>0 and l<=sl) or (s<0 and h>=sl): out=(sl-pe)*s;why='SL';break
        if tg and ((s>0 and h>=tg) or (s<0 and l<=tg)): out=(tg-pe)*s;why='T';break
        if r['exit_reason']=='Time' and m>=tex: out=(b[m][0]-pe)*s;why='Time';break
    if out is None: continue
    rows.append((r,out,why));diff[r['setup']].append((D,float(r['points']),out))
print("not in our data:",miss,"| entry price mismatch >3pts:",mism)
for s,L in diff.items():
    gap=[p-o for _,p,o in L]
    print(f"{s}: n{len(L)} file total {sum(p for _,p,_ in L):+.0f} | our 1m re-sim (no cost) {sum(o for *_,o in L):+.0f} | avg diff {sum(gap)/len(gap):+.1f} | big diffs >20: {sum(abs(g)>20 for g in gap)}")
    Yr=collections.defaultdict(float)
    for D,p,o in L: Yr[D[:4]]+=o-5
    print("   our re-sim after cost 5:",{y:round(v) for y,v in sorted(Yr.items())},"total",round(sum(Yr.values())))
big=sorted(((abs(float(r['points'])-o),r['date'],r['setup'],r['points'],round(o,1),w) for r,o,w in rows),reverse=True)[:8]
for x in big: print(x)
import pickle
RS=0.65*65
B=pickle.load(open('/tmp/bot_idx.pkl','rb'))['nifty'];bot=collections.defaultdict(float)
for t in B: bot[t['D']]+=t['rs']
mid=collections.defaultdict(float);piv=collections.defaultdict(float)
for r,o,w in rows:
    if r['date']<'2023-10': continue
    (mid if r['setup']=='Midday' else piv)[r['date']]+=(o-5)*RS
def dd(s):
    eq=pk=d=0
    for v in s: eq+=v;pk=max(pk,eq);d=min(d,eq-pk)
    return d
days=sorted(set(bot)|set(mid)|set(piv))
for nm,P in [("PDH",[bot]),("file Midday",[mid]),("file PivRetest",[piv]),("PDH+Midday",[bot,mid]),("PDH+PivRetest",[bot,piv]),("PDH+both",[bot,mid,piv])]:
    s=[sum(p.get(D,0) for p in P) for D in days];M=collections.defaultdict(float)
    for D,v in zip(days,s): M[D[:7]]+=v
    print(f"{nm:16} Rs{sum(s):+10,.0f} DD{dd(s):9,.0f} months+ {sum(v>0 for v in M.values())}/{len(M)}")
import pickle as pk2
pm=dict()
exec(open('research/pm_recheck.py').read().split('RS=0.65*65')[0])
ours=set(D for D in run(80))
fm=set(r['date'] for r,o,w in rows if r['setup']=='Midday')
print("our midday-momentum days",len(ours),"| file Midday days",len(fm),"| overlap",len(ours&fm))
