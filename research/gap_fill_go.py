# Gap-fill continuation: gap >= G% ; first 15m close back beyond previous close (gap filled) before `last` -> trade in fill direction
# (gap-up -> PE, gap-down -> CE). Entry next 1m open. SL = min(day extreme so far +-3, entry +- slA*ATR). Target rr*R or EOD 15:12.
import collections,math,itertools
from gap_or_v7 import M,DL,opt,rep
def atr(i):
    tr=[]
    for j in range(i-14,i):
        b=M[DL[j]];pc=M[DL[j-1]][-1][4];h=max(x[2] for x in b);l=min(x[3] for x in b)
        tr.append(max(h-l,abs(h-pc),abs(l-pc)))
    return sum(tr)/14
def run(G=0.3,last=660,slA=0.5,rr=None,dirs=(1,-1)):
    T=[]
    for i in range(15,len(DL)):
        D=DL[i];b=M[D];pc=M[DL[i-1]][-1][4];o=b[0][1];g=(o-pc)/pc*100
        if abs(g)<G: continue
        gs=1 if g>0 else -1
        if gs not in dirs: continue
        s=-gs;A=atr(i)
        c15={}
        for x in b: c15.setdefault(555+(x[0]-555)//15*15,[]).append(x)
        for k in sorted(c15):
            if k>=last: break
            c=c15[k][-1][4]
            if (c-pc)*s<=0: continue
            t=k+15;bb=[x for x in b if x[0]>=t]
            if not bb: break
            ent=bb[0][1];pre=[x for x in b if x[0]<t]
            ext=max(x[2] for x in pre) if s<0 else min(x[3] for x in pre)
            sl=ext-s*3
            if slA: sl=(min(sl,ent+slA*A) if s<0 else max(sl,ent-slA*A))
            R=(ent-sl)*s
            if R<=5: break
            tg=ent+s*rr*R if rr else None;px=None
            for x in bb:
                if (s>0 and x[3]<=sl) or (s<0 and x[2]>=sl): px,to=sl,x[0];break
                if tg and ((s>0 and x[2]>=tg) or (s<0 and x[3]<=tg)): px,to=tg,x[0];break
                if x[0]>=912: px,to=x[4],x[0];break
            if px is None: px,to=bb[-1][4],bb[-1][0]
            pts=(px-ent)*s
            T.append(dict(date=D,t_in=t,t_out=to,side=s,gap=g,pts=pts,rs=opt(D,pts,t,to)))
            break
    return T
if __name__=='__main__':
    for G,last,slA,rr in itertools.product((0.2,0.3,0.4),(630,660,720),(0.3,0.5,None),(None,2)):
        rep(f"G{G} last{last} sl{slA} rr{rr}",run(G,last,slA,rr))
