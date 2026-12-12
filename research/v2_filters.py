# Re-implement v2 loss filters + VWAP Reclaim CE (morning-free days) from the PDF, on my own 5-setup trade list. No look-ahead: all inputs known at entry.
import csv,collections,gzip
exec(open('research/vwap_reclaim_check.py').read().split('best=None')[0])   # M1,DL,dly,F15,EMA,ATR,vr(),walk()
hm=lambda s:int(s[:2])*60+int(s[3:])
A=list(csv.DictReader(open('/home/claude/all_trades.csv')))
for r in A:
    for k in ('points','net','rs','entry'): r[k]=float(r[k])
def ctx(r):
    D=r['date'];i=DL.index(D);t=hm(r['entry_time']);b=[x for x in M1[D] if x[0]<t]
    hi=max(x[2] for x in b);lo=min(x[3] for x in b);ph,pl,pc=dly[DL[i-1]];o=M1[D][0][1]
    return dict(pos=(r['entry']-lo)/max(hi-lo,1e-9),rng=hi-lo,gap=(o-pc)/pc,pdpos=(pc-pl)/(ph-pl),above_open=r['entry']>o,atr=ATR.get(D,220))
for r in A: r.update(ctx(r))
def skip(r,p):
    s=1 if r['side']=='CE' else -1
    if r['setup']=='PDH bot': return (s<0 and r['pos']<=1-p['pdh']) or (s>0 and r['pos']>=p['pdh'])
    if r['setup']=='Midday Breakout': return (s>0 and r['gap']<-p['gap']) or (s<0 and r['gap']>p['gap'])
    if r['setup']=='Pivot Retest': return r['pdpos']<=p['piv'] or r['above_open']
    if r['setup']=='First 15m PE': return r['rng']<p['fc']*r['atr']
    return False
P0=dict(pdh=0.98,gap=0.002,piv=0.20,fc=0.30)
def summ(L):
    Y=collections.defaultdict(float)
    for r in L: Y[r['date'][:4]]+=r['rs']
    return Y
K=[r for r in A if not skip(r,P0)];Dr=[r for r in A if skip(r,P0)]
print(f"filters drop {len(Dr)} trades (win {sum(r['net']>0 for r in Dr)/len(Dr):.0%}, Rs{sum(r['rs'] for r in Dr):+,.0f}) | per setup:",collections.Counter(r['setup'] for r in Dr))
V2={(r['date'],r['setup'],r['entry_time']) for r in csv.DictReader(open('/mnt/user-data/uploads/85f38648-NIFTY_v2_system_trades.csv'))}
print("my dropped set == v2 dropped set:",sum((r['date'],r['setup'],r['entry_time']) not in V2 for r in Dr),"of",len(Dr))
for nm,sel in (("train 2022-24",lambda r:r['date']<'2025'),("test 2025-26",lambda r:r['date']>='2025')):
    a=[r for r in Dr if sel(r)];print(f"  dropped in {nm}: {len(a)} trades Rs{sum(r['rs'] for r in a):+,.0f}")
print("neighbour thresholds (dropped Rs, train/test):")
for pdh in (0.97,0.99):
  for gap in (0.0015,0.003):
    for piv in (0.15,0.25):
      for fc in (0.25,0.35):
        p=dict(pdh=pdh,gap=gap,piv=piv,fc=fc);d=[r for r in A if skip(r,p)]
        tr=sum(r['rs'] for r in d if r['date']<'2025');te=sum(r['rs'] for r in d if r['date']>='2025')
        print(f"   pdh{pdh} gap{gap} piv{piv} fc{fc}: n{len(d)} train Rs{tr:+,.0f} test Rs{te:+,.0f}")
# ---- VWAP reclaim CE on days with no earlier entry from the 5 setups (all signals, before filters? PDF: 'no other setup entry in the morning')
first={}
for r in A: first[r['date']]=min(first.get(r['date'],999),hm(r['entry_time']))
VW=[]
for D in ATR:
    e=vr(D,4,660,870)
    if not e: continue
    if first.get(D,999)<=e[0]: continue
    ent=[x for x in M1[D] if x[0]>=e[0]][0][1];R=ent-e[2]
    if R<=0: continue
    px,_=walk(M1[D],e[0],1,ent,e[2],ent+R);VW.append(dict(date=D,rs=(px-ent-5)*0.65*65,net=px-ent-5,entry_time=f"{e[0]//60:02}:{e[0]%60:02}"))
Y=summ(VW);fd=set(r['date'] for r in csv.DictReader(open('/mnt/user-data/uploads/a207cc22-VWAP_reclaim_CE_trades.csv')))
print(f"\nVWAP CE (no earlier entry that day): n{len(VW)} match file {len({r['date'] for r in VW}&fd)}/132 win {sum(r['net']>0 for r in VW)/len(VW):.0%} Rs{sum(Y.values()):+,.0f} |",{y:round(v) for y,v in sorted(Y.items())})
# ---- totals
def tot(L):
    Y=summ(L);s=sorted(L,key=lambda r:(r['date'],r['entry_time']));eq=pk=d=0
    for r in s: eq+=r['rs'];pk=max(pk,eq);d=min(d,eq-pk)
    M=collections.defaultdict(float)
    for r in L: M[r['date'][:7]]+=r['rs']
    return f"n{len(L)} Rs{sum(Y.values()):+,.0f} DD Rs{d:,.0f} lossMonths {sum(v<0 for v in M.values())}/{len(M)} | "+' '.join(f"{y}:{v/1000:+.0f}k" for y,v in sorted(Y.items()))
print("\nOLD 5 setups      ",tot(A))
print("5 + filters       ",tot(K))
print("5 + filters + VWAP",tot(K+VW))

print("\n==== OLD (PDH bot only) vs NEW v2, actual points, 1 lot")
NEW=K+VW;OLD=[r for r in A if r['setup']=='PDH bot']
for nm,L in (("OLD",OLD),("NEW",NEW)): print(nm,tot(L))
mo=lambda L:{m:v for m,v in sorted((lambda M:[(k,M[k]) for k in M])(collections.Counter()).__iter__())} if False else None
for nm,L in (("OLD",OLD),("NEW",NEW)):
    M=collections.defaultdict(float);N=collections.Counter()
    for r in L:
        if r['date'][:4]=='2026': M[r['date'][:7]]+=r['rs'];N[r['date'][:7]]+=1
    print(nm,"2026:",' '.join(f"{m[5:]}:{M[m]/1000:+.1f}k({N[m]})" for m in sorted(M)))
