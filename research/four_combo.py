# 4 strategies together: PDH bot + Midday Breakout + Pivot Retest PE + First-15m PE (skip gap-down). Overlaps, capital, rupees.
import collections,pickle
src=open('research/lab_verify.py').read().split('print("== first candle')[0];exec(src)
def sim2(b,em,s,sl):
    nx=[x for x in b if x[0]>=em];ent=nx[0][1];R=(ent-sl)*s;K=ent/25000
    for m,o,h,l,c in nx:
        if (s>0 and l<=sl) or (s<0 and h>=sl): return -R/K-5,m
        if m>=912: return (c-ent)*s/K-5,m
    return (nx[-1][4]-ent)*s/K-5,nx[-1][0]
RS=0.65*65;S0='2023-10'
TR=collections.defaultdict(list)   # D -> list of (name, entry_min, exit_min, rs)
for D in CTX:
    if D<S0 or CTX[D]['atr'] is None: continue
    e=fc_retest(D)
    if not e: continue
    if (M1[D][0][1]-CTX[D]['pdc'])/(M1[D][0][1]/25000)<-30: continue
    v,tx=sim2(M1[D],e[0],e[1],e[2]);TR[D].append(('FC15',e[0],tx,v*RS))
for t in pickle.load(open('/tmp/final_mine.pkl','rb')):
    if t['D']>=S0: TR[t['D']].append((t['st'],t['t0'],t['tx'],(t['v']-5)*RS))
for t in pickle.load(open('/tmp/bot_idx.pkl','rb'))['nifty']:
    TR[t['D']].append(('PDH',t['em'],t['em']+60,t['rs']))   # PDH max hold 1h (time stop) -> exit <= em+60
days=sorted(TR)
# overlap / capital: max simultaneous open lots (PDH rs already includes its lots; count PDH A+ as 2)
lotsPDH={(t['D'],t['em']):t['lots'] for t in pickle.load(open('/tmp/bot_idx.pkl','rb'))['nifty']}
mx=collections.Counter();same=collections.Counter()
for D in days:
    L=TR[D];same[len(L)]+=1
    peak=0
    for _,a,_,_ in L:
        open_=sum((lotsPDH.get((D,x[1]),1) if x[0]=='PDH' else 1) for x in L if x[1]<=a<x[2])
        peak=max(peak,open_)
    mx[peak]+=1
print("trades per day:",dict(sorted(same.items())),"| max lots open at same time:",dict(sorted(mx.items())))
def dd(s):
    eq=pk=d=0
    for v in s: eq+=v;pk=max(pk,eq);d=min(d,eq-pk)
    return d
names=['PDH','Midday','PivRetest','FC15']
for nm in names:
    s=[sum(x[3] for x in TR[D] if x[0]==nm) for D in days];n=sum(1 for D in days for x in TR[D] if x[0]==nm)
    print(f"{nm:10} {n:4}tr Rs{sum(s):+10,.0f} DD{dd(s):9,.0f}")
def combo(sel,cap=None):
    s=[]
    for D in days:
        L=sorted([x for x in TR[D] if x[0] in sel],key=lambda x:x[1]);tot=0;opened=[]
        for x in L:
            if cap:
                live=[y for y in opened if y[1]<=x[1]<y[2]]
                if len(live)>=cap: continue
            opened.append(x);tot+=x[3]
        s.append(tot)
    M=collections.defaultdict(float);Y=collections.defaultdict(float)
    for D,v in zip(days,s): M[D[:7]]+=v;Y[D[:4]]+=v
    return sum(s),dd(s),sum(v>0 for v in M.values()),len(M),min(M.values()),Y
for lab,sel,cap in [("PDH+Midday+Piv+FC15 (all)",names,None),("same, max 1 trade open at a time",names,1),("same, max 2 open",names,2),("PDH+Midday+FC15 (no Piv)",['PDH','Midday','FC15'],None)]:
    t,d,mp,mn,w,Y=combo(sel,cap)
    print(f"{lab:36} Rs{t:+10,.0f} DD{d:9,.0f} months+ {mp}/{mn} worst Rs{w:,.0f} | "+' '.join(f"{y}:{v/1000:+.0f}k" for y,v in sorted(Y.items())))
