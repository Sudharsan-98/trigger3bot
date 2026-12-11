exec(open('bot_plus_fc.py').read().split('print("from"')[0])
import collections
def gap_trades(gmin=0.4,rr=3):
    G=[]
    for di in range(1,len(DL)):
        D=DL[di]
        if D[:7]<start: continue
        p=days[DL[di-1]];t=days[D];pc=p[-1]['c'];o=t[0]['o'];g=(o-pc)/pc*100
        if abs(g)<gmin: continue
        K=o/25000
        orb=[b for b in t if b['m']<570];H=max(b['h'] for b in orb);L=min(b['l'] for b in orb)
        for i,b in enumerate(t):
            if b['m']<570: continue
            if b['m']>=720 or i+1>=len(t): break
            s=1 if b['c']>H else -1 if b['c']<L else 0
            if not s: continue
            ent=t[i+1]['o'];sl=(L if s>0 else H)-s*3*K;R=(ent-sl)*s
            if R<8*K: break
            tg=ent+s*rr*R;out=None;xm=t[-1]['m']
            for x in t[i+1:]:
                if (s>0 and x['l']<=sl) or (s<0 and x['h']>=sl): out=-R;xm=x['m'];break
                if (s>0 and x['h']>=tg) or (s<0 and x['l']<=tg): out=rr*R;xm=x['m'];break
                if x['m']>=912: out=(x['c']-ent)*s;xm=x['m'];break
            if out is None: out=(t[-1]['c']-ent)*s
            G.append(dict(D=D,em=t[i+1]['m'],xm=xm,v=out/K-COST,nm='GAP',R=R/K,side=s,up=g>0));break
    return G
GP=gap_trades()
import statistics as st
print("gap trades",len(GP),"avg R",round(st.mean(x['R'] for x in GP)),"median R",round(st.median(x['R'] for x in GP)),"avg loss",round(st.mean(x['v'] for x in GP if x['v']<0)))
FC=fc_trades()
FC3=[dict(a,v=a['v']*3) for a in FC]
ov=sum(1 for a in GP if overlap(a)); print("gap trades overlapping a bot trade in time:",ov)
summ(BOT,"Bot")
summ(GP,"Gap only (1 lot)")
summ(BOT+FC3,"Bot + FC3 (current)")
summ(BOT+FC3+GP,"Bot + FC3 + Gap")
summ(BOT+FC3+[a for a in GP if not overlap(a)],"Bot + FC3 + Gap (skip if bot open)")
print("---- R caps")
for cap in (60,80,100):
    G=[a for a in GP if a['R']<=cap]
    Y=collections.defaultdict(float)
    for a in G: Y[a['D'][:4]]+=a['v']
    summ(G,f"Gap only R<={cap}")
    summ(BOT+FC3+G,f"Bot + FC3 + Gap R<={cap}")
