# Break-then-retest on other levels. 3m data -> 5m, 2015-2026, 25k pts, cost 5. Robust = + in both halves.
import json,collections
raw={}
for f,lo,hi in (('/home/claude/bt/d3.json','0','2023-01-01'),('/home/claude/bt/a3.json','2023-01-01','9')):
    for k,v in json.load(open(f)).items():
        if lo<=k<hi: raw[k]=v
DL=sorted(k for k in raw if len(raw[k])>=100)
def five(b):
    g=collections.OrderedDict()
    for o,h,l,c,m in b:
        k=555+((m-555)//5)*5
        if k in g: x=g[k];x[1]=max(x[1],h);x[2]=min(x[2],l);x[3]=c
        else: g[k]=[o,h,l,c,k]
    return list(g.values())
F={D:five(raw[D]) for D in DL}
DAYH={D:(max(b[1] for b in raw[D]),min(b[2] for b in raw[D]),raw[D][0][0],raw[D][-1][3]) for D in DL}
def retest(t,K,H,L,t0,last_brk,dirn=0,buf=5,zone=10,wait=30,rr=3,maxR=60):
    """break after t0 (bar start>=t0) before last_brk; retest within wait min; returns pts or None"""
    bi=None
    for i,x in enumerate(t):
        if x[4]<t0: continue
        if x[4]>last_brk: break
        if x[3]>H and dirn>=0: s=1;bi=i;break
        if x[3]<L and dirn<=0: s=-1;bi=i;break
    if bi is None: return None
    lv=H if s>0 else L; sl=lv-s*buf*K; z=lv+s*zone*K; ent=None
    for j in range(bi+1,len(t)):
        x=t[j]
        if x[4]>=t[bi][4]+5+wait: break
        if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): return None
        if (s>0 and x[2]<=z) or (s<0 and x[1]>=z):
            ent=z if ((s>0 and x[0]>z) or (s<0 and x[0]<z)) else x[0]; st=j; break
    if ent is None: return None
    R=(ent-sl)*s
    if R<8*K or R>maxR*K: return None
    tg=ent+s*rr*R
    for j in range(st,len(t)):
        x=t[j]
        if (s>0 and x[2]<=sl) or (s<0 and x[1]>=sl): return -R/K-5
        if j>st and ((s>0 and x[1]>=tg) or (s<0 and x[2]<=tg)): return rr*R/K-5
        if x[4]>=912: return (x[3]-ent)*s/K-5
    return (t[-1][3]-ent)*s/K-5
def report(name,fn):
    T=[]
    for di in range(8,len(DL)):
        D=DL[di];r=fn(di,D)
        if r is not None: T.append((D,r))
    if not T: print(name,"none");return
    Y=collections.defaultdict(float)
    for D,v in T: Y[D[:4]]+=v
    a=sum(v for D,v in T if D<'2021');b=sum(v for D,v in T if D>='2021')
    print(f"{name:46} {len(T):4}tr win{sum(v>0 for _,v in T)/len(T):4.0%} avg{sum(v for _,v in T)/len(T):+5.1f} | 15-20 {a:+6.0f} | 21-26 {b:+6.0f} | +yrs {sum(v>0 for v in Y.values())}/{len(Y)} | 23:{Y['2023']:+.0f} 24:{Y['2024']:+.0f} 25:{Y['2025']:+.0f} 26:{Y['2026']:+.0f}")
def rng(t,a,b): x=[z for z in t if a<=z[4]<b]; return max(z[1] for z in x),min(z[2] for z in x),x[0][0],x[-1][3]
for wait in (30,60):
  report(f"15m OR break+retest (by 10:30) wait{wait}",lambda di,D:retest(F[D],F[D][0][0]/25000,*rng(F[D],555,570)[:2],570,630,wait=wait))
  report(f"15m OR, break in OR-candle colour, wait{wait}",lambda di,D:(lambda H,L,o,c:retest(F[D],o/25000,H,L,570,630,dirn=(1 if c>o else -1),wait=wait))(*rng(F[D],555,570)))
  report(f"1hr range break+retest (10:15-13:00) wait{wait}",lambda di,D:retest(F[D],F[D][0][0]/25000,*rng(F[D],555,615)[:2],615,780,wait=wait))
  report(f"1hr range, colour dir, wait{wait}",lambda di,D:(lambda H,L,o,c:retest(F[D],o/25000,H,L,615,780,dirn=(1 if c>o else -1),wait=wait))(*rng(F[D],555,615)))
  report(f"PDH/PDL break+retest (9:30-13:00) wait{wait}",lambda di,D:retest(F[D],F[D][0][0]/25000,DAYH[DL[di-1]][0],DAYH[DL[di-1]][1],570,780,wait=wait))
  def nr7(di,D):
      rr_=[DAYH[DL[k]][0]-DAYH[DL[k]][1] for k in range(di-7,di)]
      if rr_[-1]!=min(rr_): return None
      return retest(F[D],F[D][0][0]/25000,DAYH[DL[di-1]][0],DAYH[DL[di-1]][1],555,780,wait=wait)
  report(f"NR7 day -> PDH/PDL break+retest wait{wait}",nr7)
  def inside(di,D):
      a,b=DAYH[DL[di-1]],DAYH[DL[di-2]]
      if not (a[0]<b[0] and a[1]>b[1]): return None
      return retest(F[D],F[D][0][0]/25000,a[0],a[1],555,780,wait=wait)
  report(f"Inside day -> PDH/PDL break+retest wait{wait}",inside)
  report(f"First 15m candle (3x5m) break by 9:45 colour wait{wait}",lambda di,D:(lambda H,L,o,c:retest(F[D],o/25000,H,L,570,580,dirn=(1 if c>o else -1),wait=wait))(*rng(F[D],555,570)))
