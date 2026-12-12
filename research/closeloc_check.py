# close_loc (other session): yesterday close in top/bottom q of range -> today 15m close beyond first-30min high/low -> follow.
import collections,csv,pickle
src=open('research/lab_verify.py').read().split('print("== first candle')[0];exec(src)
F=list(csv.DictReader(open('/mnt/user-data/uploads/2f77ab11-NEW_closeloc_trades.csv')))
hm=lambda s:int(s[:2])*60+int(s[3:])
# 1) re-sim file trades on our 1m (target / SL / 15:12)
def run_path(b,t0,s,ent,sl,tg):
    for m,o,h,l,c in b:
        if m<t0: continue
        if (s>0 and l<=sl) or (s<0 and h>=sl): return (sl-ent)*s
        if tg and ((s>0 and h>=tg) or (s<0 and l<=tg)): return (tg-ent)*s
        if m>=912: return (c-ent)*s
    return (b[-1][4]-ent)*s
ok=[];mis=0
for r in F:
    D=r['date']
    if D not in M1: continue
    b=M1[D];t0=hm(r['entry_time']);e1=[x for x in b if x[0]==t0]
    if not e1: continue
    if abs(e1[0][1]-float(r['entry']))>3: mis+=1
    v=run_path(b,t0,1 if r['buy']=='CE' else -1,float(r['entry']),float(r['sl']),float(r['target']))
    ok.append((D,float(r['points']),v))
print(f"file trades checked {len(ok)} | entry mismatch {mis} | file pts {sum(p for _,p,_ in ok):+.0f} vs our 1m (no cost) {sum(v for *_,v in ok):+.0f} | diffs>20: {sum(abs(p-v)>20 for _,p,v in ok)}")
# 2) independent rebuild
def cl(D,q,fc,cap,until):
    x=CTX[D];i=DL.index(D);ph,pl,pc=dly[DL[i-1]][1],dly[DL[i-1]][2],dly[DL[i-1]][3]
    pos=(pc-pl)/(ph-pl);dd=1 if pos>=1-q else -1 if pos<=q else 0
    if not dd: return None
    f=agg(M1[D],15);nb=fc//15;hi=max(z[2] for z in f[:nb]);lo=min(z[3] for z in f[:nb])
    for k in range(nb,len(f)-1):
        z=f[k]
        if z[0]>until: return None
        if dd==1 and z[4]>hi: return f[k+1][0],1,max(lo,z[4]-cap*x['atr'])
        if dd==-1 and z[4]<lo: return f[k+1][0],-1,min(hi,z[4]+cap*x['atr'])
        if (dd==1 and z[4]<lo) or (dd==-1 and z[4]>hi): return None
    return None
fdates={r['date'] for r in F}
res={}
for q in (0.15,0.25):
  for fc in (15,30):
    for cap in (0.3,0.5):
      for tg in (1,1.5,2,None):
        T=[]
        for D in CTX:
            if CTX[D]['atr'] is None: continue
            e=cl(D,q,fc,cap,660)
            if not e: continue
            nx=[x for x in M1[D] if x[0]>=e[0]];ent=nx[0][1];R=(ent-e[2])*e[1]
            if R<=0: continue
            v=run_path(M1[D],e[0],e[1],ent,e[2],ent+e[1]*tg*R if tg else None)*25000/ent-5
            T.append((D,v))
        Y=collections.defaultdict(float)
        for D,v in T: Y[D[:4]]+=v
        gp=sum(v for _,v in T if v>0);gl=-sum(v for _,v in T if v<0)
        match=len({D for D,_ in T}&fdates)
        res[(q,fc,cap,tg)]=T
        print(f"q{q} fc{fc} cap{cap} tg{tg}: n{len(T):3} match{match:3} win{sum(v>0 for _,v in T)/len(T):4.0%} PF{gp/gl:4.2f} | "+' '.join(f"{y[2:]}:{v:+5.0f}" for y,v in sorted(Y.items())))
pickle.dump(res,open('/tmp/closeloc.pkl','wb'))
