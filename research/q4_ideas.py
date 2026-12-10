import json,collections,sys
d=json.load(open('/home/claude/bt/a5.json'))
days=[k for k in sorted(d) if len(d[k])>=60]
COST=4
def run(D,t,p,rng10,idea):
    pdh=max(b[1] for b in p);pdl=min(b[2] for b in p);pc=p[-1][3];o=t[0][0]
    def go(i,s,sl,tg=None,ent=None):
        ent=t[i+1][0] if ent is None else ent
        risk=abs(ent-sl)
        if risk<5: return None
        for j in range(i+1,len(t)):
            x=t[j]
            if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): return -risk-COST
            if tg and ((s>0 and x[1]>=ent+tg) or (s<0 and x[2]<=ent-tg)): return tg-COST
            if x[4]>=915: return (x[3]-ent)*s-COST
        return (t[-1][3]-ent)*s-COST
    if idea=='A 1hr range break, SL mid, hold':
        f=[b for b in t if b[4]<615];hh=max(b[1] for b in f);hl=min(b[2] for b in f);mid=(hh+hl)/2
        for i,b in enumerate(t):
            if b[4]<615 or b[4]>840: continue
            if b[3]>hh: return go(i,1,mid)
            if b[3]<hl: return go(i,-1,mid)
    if idea=='B 15m ORB, SL other side, hold':
        hh=max(b[1] for b in t[:3]);hl=min(b[2] for b in t[:3])
        for i,b in enumerate(t[3:],3):
            if b[4]>720: break
            if b[3]>hh: return go(i,1,hl)
            if b[3]<hl: return go(i,-1,hh)
    if idea=='C strong first 15m -> follow, hold':
        hh=max(b[1] for b in t[:3]);hl=min(b[2] for b in t[:3]);c=t[2][3]
        r=hh-hl
        if r<0.25*rng10: return None
        if c>=hh-0.2*r: return go(2,1,hl)
        if c<=hl+0.2*r: return go(2,-1,hh)
    if idea=='D 1hr break, SL mid, TG 2R':
        f=[b for b in t if b[4]<615];hh=max(b[1] for b in f);hl=min(b[2] for b in f);mid=(hh+hl)/2
        for i,b in enumerate(t):
            if b[4]<615 or b[4]>840: continue
            if b[3]>hh: e=t[i+1][0];return go(i,1,mid,2*abs(e-mid))
            if b[3]<hl: e=t[i+1][0];return go(i,-1,mid,2*abs(e-mid))
    if idea=='E late-day reversal 14:00':
        i=[k for k,b in enumerate(t) if b[4]==840]
        if not i: return None
        i=i[0];mv=t[i][3]-o
        if abs(mv)<0.6*rng10: return None
        s=-1 if mv>0 else 1
        lo=min(b[2] for b in t[:i+1]);hi=max(b[1] for b in t[:i+1])
        return go(i,s,(hi+5) if s<0 else (lo-5))
    return None
IDEAS=['A 1hr range break, SL mid, hold','B 15m ORB, SL other side, hold','C strong first 15m -> follow, hold','D 1hr break, SL mid, TG 2R','E late-day reversal 14:00']
res={k:collections.defaultdict(list) for k in IDEAS}
for di in range(11,len(days)):
    D=days[di]
    if D<'2023-01-01':continue
    t=[b for b in d[D] if 555<=b[4]<=925];p=[b for b in d[days[di-1]] if 555<=b[4]<=925]
    rng10=sum(max(b[1] for b in d[days[k]])-min(b[2] for b in d[days[k]]) for k in range(di-10,di))/10
    k=25000/t[0][0]
    for idea in IDEAS:
        r=run(D,t,p,rng10,idea)
        if r is not None: res[idea][D[:7]].append(r*k)
for idea in IDEAS:
    m=res[idea]; q4=[m.get(x,[]) for x in ('2026-10','2026-11','2026-12')]
    yr=collections.defaultdict(float)
    for mo,v in m.items(): yr[mo[:4]]+=sum(v)
    pos=sum(1 for v in m.values() if sum(v)>0)
    print(f"{idea}\n   Q4-2026: Oct {sum(q4[0]):+.0f} ({len(q4[0])}tr)  Nov {sum(q4[1]):+.0f} ({len(q4[1])})  Dec {sum(q4[2]):+.0f} ({len(q4[2])})"
          f"\n   2023-26: "+'  '.join(f"{y} {v:+.0f}" for y,v in sorted(yr.items()))+f"   total {sum(yr.values()):+.0f}  months+ {pos}/{len(m)}")
