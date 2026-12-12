import collections,pickle
src=open('research/four_combo.py').read().split("RS=0.65*65;S0='2023-10'")[0];exec(src)
RS=0.65*65;S0='2022-09'
S=collections.defaultdict(lambda:collections.defaultdict(float))  # strat -> D -> rs
for D in CTX:
    if D<S0 or CTX[D]['atr'] is None: continue
    e=fc_retest(D)
    if not e or (M1[D][0][1]-CTX[D]['pdc'])/(M1[D][0][1]/25000)<-30: continue
    S['FC15'][D]+=sim2(M1[D],e[0],e[1],e[2])[0]*RS
for t in pickle.load(open('/tmp/final_mine.pkl','rb')):
    if t['D']>=S0: S[t['st']][t['D']]+=(t['v']-5)*RS
for D,v in pickle.load(open('/tmp/pdh_2022.pkl','rb')).items(): S['PDH'][D]+=v
exec(open('research/pm_recheck.py').read().split('RS=0.65*65')[0])
for D,v in run(80).items():
    if D>=S0: S['MidMom'][D]+=v*RS
days=sorted({D for s in S.values() for D in s})
def stats(sel):
    s=[sum(S[n].get(D,0) for n in sel) for D in days];Y=collections.defaultdict(float);M=collections.defaultdict(float)
    for D,v in zip(days,s): Y[D[:4]]+=v;M[D[:7]]+=v
    eq=pk=d=0
    for v in s: eq+=v;pk=max(pk,eq);d=min(d,eq-pk)
    return Y,sum(s),d,sum(v>0 for v in M.values()),len(M)
rows=[("PDH",['PDH']),("Midday momentum (old)",['MidMom']),("Midday Breakout (PDF)",['Midday']),("Pivot Retest PE (PDF)",['PivRetest']),("First 15m PE",['FC15']),
      ("OLD: PDH + MidMom",['PDH','MidMom']),("NEW: PDH+Midday+Piv+FC15",['PDH','Midday','PivRetest','FC15'])]
for nm,sel in rows:
    Y,t,d,mp,mn=stats(sel)
    print(f"{nm:26} "+' '.join(f"{y}:{Y.get(y,0)/1000:+6.0f}k" for y in ('2022','2023','2024','2025','2026'))+f" | total Rs{t/1e5:+.2f}L DD Rs{d/1000:.0f}k months+ {mp}/{mn}")
CL=pickle.load(open('/tmp/closeloc.pkl','rb'))[(0.15,30,0.5,1.5)]
for D,v in CL:
    if D>=S0: S['CloseLoc'][D]+=v*RS
days=sorted({D for s in S.values() for D in s})
for nm,sel in [("CloseLoc",['CloseLoc']),("NEW4 + CloseLoc",['PDH','Midday','PivRetest','FC15','CloseLoc'])]:
    Y,t,d,mp,mn=stats(sel)
    print(f"{nm:26} "+' '.join(f"{y}:{Y.get(y,0)/1000:+6.0f}k" for y in ('2022','2023','2024','2025','2026'))+f" | total Rs{t/1e5:+.2f}L DD Rs{d/1000:.0f}k months+ {mp}/{mn}")
