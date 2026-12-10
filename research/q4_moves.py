# Oct-Dec 2026: find big 5m legs (>=70 pts on closes) and describe what happened at their start
import json,collections
d=json.load(open('/home/claude/bt/a5.json'))
days=[k for k in sorted(d) if len(d[k])>=60]
def hm(m): return f"{m//60}:{m%60:02d}"
rows=[];stat=collections.Counter()
for di,D in enumerate(days):
    if not ('2026-10-01'<=D<='2026-12-10'): continue
    t=[b for b in d[D] if 555<=b[4]<=925]; p=[b for b in d[days[di-1]] if 555<=b[4]<=925]
    pdh=max(b[1] for b in p);pdl=min(b[2] for b in p);pc=p[-1][3]
    o=t[0][0]; gap=o-pc
    f=[b for b in t if b[4]<615]; hh=max(b[1] for b in f);hl=min(b[2] for b in f)
    o15h=max(b[1] for b in t[:3]);o15l=min(b[2] for b in t[:3])
    H=max(b[1] for b in t);L=min(b[2] for b in t);C=t[-1][3]
    # vwap
    vw=[];pv=vv=0
    for b in t:
        tp=(b[1]+b[2]+b[3])/3;v=b[5] if len(b)>5 else 1;pv+=tp;vv+=1;vw.append(pv/vv)
    c=[b[3] for b in t]
    piv=[0];dr=0;ex=0
    for i in range(1,len(c)):
        if dr==0:
            if abs(c[i]-c[0])>=70: dr=1 if c[i]>c[0] else -1;ex=i
            continue
        if dr==1 and c[i]>=c[ex]: ex=i
        if dr==-1 and c[i]<=c[ex]: ex=i
        if dr==1 and c[ex]-c[i]>=70: piv.append(ex);dr=-1;ex=i
        elif dr==-1 and c[i]-c[ex]>=70: piv.append(ex);dr=1;ex=i
    piv.append(ex)
    day=f"{D[5:]} gap{gap:+.0f} O{o:.0f} H{H:.0f} L{L:.0f} C{C:.0f} | PDH{pdh:.0f} PDL{pdl:.0f} | 15m {o15l:.0f}-{o15h:.0f} | 1h {hl:.0f}-{hh:.0f}"
    legs=[]
    for k in range(1,len(piv)):
        a,b=piv[k-1],piv[k];mv=c[b]-c[a]
        if abs(mv)<70: continue
        s=1 if mv>0 else -1; m0=t[a][4]
        # context at start
        ctx=[]
        if a==0: ctx.append('open')
        lo,hi=(t[a][2],t[a][1])
        for nm,v in (('PDH',pdh),('PDL',pdl),('1hH',hh if m0>=615 else None),('1hL',hl if m0>=615 else None),('15mH',o15h if m0>=570 else None),('15mL',o15l if m0>=570 else None),('PC',pc)):
            if v and lo-20<=v<=hi+20: ctx.append('at '+nm)
        # did it break a level within first 30 min of the leg?
        for nm,v in (('PDH',pdh),('PDL',pdl),('15mH',o15h),('15mL',o15l),('1hH',hh),('1hL',hl)):
            seg=c[a:min(b,a+6)+1]
            if any((x-v)*s>0 for x in seg) and (c[a]-v)*s<=0: ctx.append('breaks '+nm)
        legs.append(f"  {'CE' if s>0 else 'PE'} {hm(m0)}->{hm(t[b][4])} {mv:+.0f}  [{', '.join(ctx) or '-'}]")
        stat['CE' if s>0 else 'PE']+=1; stat['hour%d'%(m0//60)]+=1
        for x in ctx: stat[x]+=1
    rows.append(day+"\n"+"\n".join(legs))
print("\n".join(rows)); print(stat)
