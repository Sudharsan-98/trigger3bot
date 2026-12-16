# Breakdown-day continuation: yesterday closed beyond the day-before's low (PE) / high (CE).
# Today: first 15m close beyond the 9:15-9:30 OR on the same side, before `last` -> entry next 1m open.
# SL = other side of OR, capped at slA*ATR. Exit target rr*R or 15:12.
import itertools,collections
from gap_or_v7 import M,DL,opt,rep
from gap_fill_go import atr
DAY={d:(max(x[2] for x in M[d]),min(x[3] for x in M[d]),M[d][-1][4]) for d in DL}
def run(last=660,slA=0.5,rr=None,dirs=(1,-1),orm=570,need='brk'):
    T=[]
    for i in range(16,len(DL)):
        D=DL[i];b=M[D];h1,l1,c1=DAY[DL[i-1]];h2,l2,c2=DAY[DL[i-2]]
        s=0
        if need=='brk': s=-1 if c1<l2 else 1 if c1>h2 else 0
        elif need=='any': s=None
        if s==0: continue
        A=atr(i);orb=[x for x in b if x[0]<orm];H=max(x[2] for x in orb);L=min(x[3] for x in orb)
        c15={}
        for x in b: c15.setdefault(555+(x[0]-555)//15*15,[]).append(x)
        for k in sorted(c15):
            if k<orm: continue
            if k>=last: break
            c=c15[k][-1][4]
            ss=1 if c>H else -1 if c<L else 0
            if ss==0: continue
            if s is not None and ss!=s: break
            if ss not in dirs: break
            t=k+15;bb=[x for x in b if x[0]>=t]
            if not bb: break
            ent=bb[0][1];sl=(L-3) if ss>0 else (H+3)
            if slA: sl=max(sl,ent-slA*A) if ss>0 else min(sl,ent+slA*A)
            R=(ent-sl)*ss
            if R<=5: break
            tg=ent+ss*rr*R if rr else None;px=None
            for x in bb:
                if (ss>0 and x[3]<=sl) or (ss<0 and x[2]>=sl): px,to=sl,x[0];break
                if tg and ((ss>0 and x[2]>=tg) or (ss<0 and x[3]<=tg)): px,to=tg,x[0];break
                if x[0]>=912: px,to=x[4],x[0];break
            if px is None: px,to=bb[-1][4],bb[-1][0]
            pts=(px-ent)*ss
            T.append(dict(date=D,t_in=t,t_out=to,side=ss,pts=pts,rs=opt(D,pts,t,to)))
            break
    return T
if __name__=='__main__':
    for need,dirs in (('brk',(-1,)),('brk',(1,)),('brk',(1,-1)),('any',(-1,)),('any',(1,))):
        for last,slA,rr in itertools.product((630,690),(0.3,0.5),(None,2)):
            rep(f"{need} {dirs} last{last} sl{slA} rr{rr}",run(last,slA,rr,dirs,need=need))
    T=run(630,0.5,None,(-1,))
    print([(x['date'],round(x['pts']),round(x['rs'])) for x in T if x['date']>='2026-11-20'])
