# Gap-day 15-min opening-range break (both sides), 1-min data 2022-09..2026-12, realistic option model A (expiry >= 4 days).
# Rule: |gap| >= G% vs prev close. OR = 9:15-9:30. First 3m candle close beyond OR before 12:00 -> enter next 1m open,
# side = break side. SL = other side of OR -/+3. Skip if R > cap. Target 3R, else exit 15:12.
import csv,gzip,collections,math,datetime,itertools,sys
M=collections.defaultdict(list)
for D,m,o,h,l,c in list(csv.reader(gzip.open('/tmp/n1m.csv.gz','rt')))[1:]: M[D].append((int(m),float(o),float(h),float(l),float(c)))
DL=sorted(d for d in M if len(M[d])>=300)
def dte(D):
    d=datetime.date.fromisoformat(D);wd=3 if d<datetime.date(2025,9,1) else 1
    n=(wd-d.weekday())%7
    return n if n>=4 else n+7
def opt(D,pts,tin,tout): return (0.65*pts-9/math.sqrt(dte(D))*(tout-tin)/60-2)*65
def run(G=0.4,cap=100,rr=3,last=720,side_mode='both'):
    T=[]
    for i in range(1,len(DL)):
        D=DL[i];b=M[D];pc=M[DL[i-1]][-1][4];o=b[0][1];g=(o-pc)/pc*100
        if abs(g)<G: continue
        orb=[x for x in b if x[0]<570];H=max(x[2] for x in orb);L=min(x[3] for x in orb)
        c3={}
        for x in b:
            k=555+(x[0]-555)//3*3
            c3[k]=x[4]
        for k in sorted(c3):
            if k<570: continue
            if k>=last: break
            c=c3[k];s=1 if c>H else -1 if c<L else 0
            if not s: continue
            if side_mode=='with' and s*g<0: break
            if side_mode=='against' and s*g>0: break
            t=k+3;bb=[x for x in b if x[0]>=t]
            if not bb: break
            ent=bb[0][1];sl=(L-3) if s>0 else (H+3);R=(ent-sl)*s
            if R<=5 or R>cap: break
            tg=ent+s*rr*R;px=None
            for x in bb:
                if (s>0 and x[3]<=sl) or (s<0 and x[2]>=sl): px,to=sl,x[0];break
                if (s>0 and x[2]>=tg) or (s<0 and x[3]<=tg): px,to=tg,x[0];break
                if x[0]>=912: px,to=x[4],x[0];break
            if px is None: px,to=bb[-1][4],bb[-1][0]
            pts=(px-ent)*s
            T.append(dict(date=D,t_in=t,t_out=to,side=s,gap=g,pts=pts,rs=opt(D,pts,t,to)))
            break
    return T
def rep(name,T):
    Y=collections.defaultdict(float);eq=pk=dd=0
    for x in T: Y[x['date'][:4]]+=x['rs'];eq+=x['rs'];pk=max(pk,eq);dd=min(dd,eq-pk)
    w=sum(x['rs']>0 for x in T)
    print(f"{name:34} n{len(T):3} win{w*100//max(1,len(T))}% tot {sum(Y.values())/1e3:+6.0f}k DD {dd/1e3:4.0f}k | "+' '.join(f"{k[2:]}:{v/1e3:+.0f}k" for k,v in sorted(Y.items())))
if __name__=='__main__':
    for G in (0.3,0.4,0.5):
        for cap in (80,100,120):
            rep(f"G{G} cap{cap}",run(G,cap))
    for sm in ('with','against'): rep(f"G0.4 cap100 {sm} gap",run(0.4,100,side_mode=sm))
    for rr in (2,4): rep(f"G0.4 cap100 rr{rr}",run(0.4,100,rr))
    T=run(0.4,100); print([ (x['date'],x['side'],round(x['pts']),round(x['rs'])) for x in T if x['date']>='2026-11'])
