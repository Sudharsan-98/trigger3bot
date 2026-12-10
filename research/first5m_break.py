# First 5m candle H/L break: which confirmations tell direction?
import json,collections
d=json.load(open('/home/claude/bt/a5.json'))
days=[k for k in sorted(d) if len(d[k])>=60]
COST=4
rows=[]
for di in range(1,len(days)):
    D=days[di]
    if D<'2023-01-01':continue
    t=[b for b in d[D] if 555<=b[4]<=925];p=[b for b in d[days[di-1]] if 555<=b[4]<=925]
    K=25000/t[0][0]
    f=t[0];H,L=f[1],f[2];pc=p[-1][3];pdh=max(b[1] for b in p);pdl=min(b[2] for b in p)
    bi=None
    for i in range(1,len(t)):
        if t[i][3]>H: s=1;bi=i;break
        if t[i][3]<L: s=-1;bi=i;break
    if bi is None or bi+1>=len(t): continue
    col=1 if f[3]>f[0] else -1
    pos=(f[3]-L)/(H-L) if H>L else .5
    gap=f[0]-pc
    ent=t[bi+1][0]
    def sim(sl,tg=None):
        for j in range(bi+1,len(t)):
            x=t[j]
            if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): return (-(abs(ent-sl)))*K-COST
            if tg and ((s>0 and x[1]>=ent+tg/K) or (s<0 and x[2]<=ent-tg/K)): return tg-COST
            if x[4]>=915: return (x[3]-ent)*s*K-COST
        return (t[-1][3]-ent)*s*K-COST
    other=L if s>0 else H; mid=(H+L)/2
    rows.append(dict(D=D,s=s,quick=t[bi][4]<=565,col=col==s,strongclose=(pos>=0.6 if s>0 else pos<=0.4),gap=gap*s>0,
        outside=(f[0]>pdh if s>0 else f[0]<pdl),rngK=(H-L)*K,
        hold=sim(other),mid=sim(mid),t40=sim(other,40),t60m=sim(mid,60)))
def show(name,f):
    R=[r for r in rows if f(r)]
    if not R: print(name,'none');return
    out=[]
    for k in ('hold','mid','t40','t60m'):
        v=[r[k] for r in R];Y=collections.defaultdict(float)
        for r in R: Y[r['D'][:4]]+=r[k]
        out.append(f"{k}: win{sum(x>0 for x in v)/len(v):4.0%} tot{sum(v):+6.0f} yrs+{sum(y>0 for y in Y.values())}/4")
    print(f"{name:42} {len(R):4}d | "+' | '.join(out))
show("any break",lambda r:True)
show("quick break (by 9:25 close)",lambda r:r['quick'])
show("break = 1st candle colour",lambda r:r['col'])
show("quick + colour",lambda r:r['quick'] and r['col'])
show("colour + strong close (1st closes near break side)",lambda r:r['col'] and r['strongclose'])
show("quick + colour + strong close",lambda r:r['quick'] and r['col'] and r['strongclose'])
show("break same side as gap",lambda r:r['gap'])
show("quick + colour + gap",lambda r:r['quick'] and r['col'] and r['gap'])
show("open outside PDH/PDL in break dir",lambda r:r['outside'])
show("1st candle small (<40 pts 25k)",lambda r:r['rngK']<40)
show("1st candle big (>80)",lambda r:r['rngK']>80)
show("quick + colour, 1st candle <80",lambda r:r['quick'] and r['col'] and r['rngK']<80)
