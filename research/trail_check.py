# Rules_2 exit changes: Pivot Retest trailing (start +0.5R, trail 0.5ATR, else 15:12); VWAP CE trailing (start +1R, trail 0.3ATR, else 15:12).
import io,contextlib,collections,pickle
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open('research/v2_filters.py').read(),g)
M1,ATR,hm,vr,tot,K,VW=g['M1'],g['ATR'],g['hm'],g['vr'],g['tot'],g['K'],g['VW']
def trail(D,t0,s,ent,sl,start,dist,eod=912):
    best=ent;R=(ent-sl)*s;csl=sl
    for m,o,h,l,c in M1[D]:
        if m<t0: continue
        if (s>0 and l<=csl) or (s<0 and h>=csl): return (csl-ent)*s
        best=max(best,h) if s>0 else min(best,l)
        if (best-ent)*s>=start*R:
            n=best-s*dist; csl=max(csl,n) if s>0 else min(csl,n)
        if m>=eod: return (c-ent)*s
    return (M1[D][-1][4]-ent)*s
def yr(L,key='net'):
    Y=collections.defaultdict(float)
    for r in L: Y[r['date'][:4]]+=r[key]
    gp=sum(r[key] for r in L if r[key]>0);gl=-sum(r[key] for r in L if r[key]<0)
    return f"n{len(L)} win{sum(r[key]>0 for r in L)/len(L):.0%} PF{gp/gl:.2f} | "+' '.join(f"{y[2:]}:{v:+.0f}" for y,v in sorted(Y.items()))
PV=[dict(r,sl=float(r["sl"])) for r in K if r["setup"]=="Pivot Retest"]
new=[]
for r in PV:
    v=trail(r['date'],hm(r['entry_time']),-1,r['entry'],r['sl'],0.5,0.5*ATR[r['date']])-5
    new.append(dict(r,net=v,rs=v*0.65*65))
print("Pivot OLD (1R/2h) ",yr(PV));print("Pivot NEW (trail) ",yr(new))
for st,dk in ((0.5,0.4),(0.5,0.6),(1,0.5),(0.3,0.5)):
    X=[dict(r,net=trail(r['date'],hm(r['entry_time']),-1,r['entry'],r['sl'],st,dk*ATR[r['date']])-5) for r in PV];print(f"   neighbour start{st}R dist{dk}ATR",yr(X))
VWn=[]
for r in VW:
    D=r['date'];e=vr(D,4,660,870);ent=[x for x in M1[D] if x[0]>=e[0]][0][1]
    v=trail(D,e[0],1,ent,e[2],1,0.3*ATR[D])-5;VWn.append(dict(r,net=v,rs=v*0.65*65,setup='VWAP',entry_time=r['entry_time']))
print("VWAP OLD (1R)      ",yr(VW));print("VWAP NEW (trail)   ",yr(VWn))
for st,dk in ((1,0.2),(1,0.4),(0.5,0.3),(1.5,0.3)):
    X=[]
    for r in VW:
        D=r['date'];e=vr(D,4,660,870);ent=[x for x in M1[D] if x[0]>=e[0]][0][1]
        X.append(dict(r,net=trail(D,e[0],1,ent,e[2],st,dk*ATR[D])-5))
    print(f"   neighbour start{st}R dist{dk}ATR",yr(X))
EXP=pickle.load(open('/tmp/expmomo.pkl','rb'))
others=[r for r in K if r['setup']!='Pivot Retest']
print("\nSYSTEM old exits + Expiry:",tot(K+VW+EXP))
print("SYSTEM Rules_2 exits + Expiry:",tot(others+new+VWn+EXP))
for nm,L in (("old",K+VW+EXP),("rules2",others+new+VWn+EXP)):
    M=collections.defaultdict(float)
    for r in L:
        if r['date']>='2026': M[r['date'][:7]]+=r['rs']
    print(nm,"2026:",' '.join(f"{m[5:]}:{v/1000:+.1f}k" for m,v in sorted(M.items())))
