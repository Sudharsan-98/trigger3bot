exec(open('bot_plus_fc.py').read().split('print("from"')[0])
src=open('pm_momentum.py').read()
exec(src[src.index("def px("):src.index("W=[")] if "def px(" in src else open('time_drift.py').read()[open('time_drift.py').read().index("def px("):open('time_drift.py').read().index("W=[")])
import collections
FC3=[dict(a,v=a['v']*3) for a in fc_trades()]
def pm(X=80,maxR=70,cost=5,T0=780):
    out=[]
    for D in DL:
        if D[:7]<start: continue
        t=[(b['o'],b['h'],b['l'],b['c'],b['m']) for b in days[D]];K=t[0][0]/25000
        s0=px(t,T0);s1=px(t,T0-60);mv=(s0-s1)/K
        if abs(mv)<X: continue
        s=1 if mv>0 else -1
        nxt=[x for x in t if x[4]>=T0]
        ent=nxt[0][0];sl=ent-s*abs(s0-s1)/2;R=(ent-sl)*s
        if R<10*K or R>maxR*K: continue
        r=None;xm=nxt[-1][4]
        for x in nxt:
            if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): r=-R;xm=x[4];break
            if x[4]>=912: r=(x[3]-ent)*s;xm=x[4];break
        if r is None: r=(t[-1][3]-ent)*s
        out.append(dict(D=D,em=T0,xm=xm,v=r/K-cost,nm='PM',side=s))
    return out
summ(BOT+FC3,"Bot+FC3 (current)")
for X,mr in ((80,70),(80,90),(60,70),(40,70)):
    P=pm(X,mr); summ(P,f"PM mom >{X} maxR{mr}"); summ(BOT+FC3+P,f"  Bot+FC3+PM >{X} maxR{mr}")
for c in (8,10):
    P=pm(80,70,cost=c); summ(P,f"PM >80 cost {c}")
P=pm(80,70);print("overlap with bot",sum(1 for a in P if overlap(a)))
