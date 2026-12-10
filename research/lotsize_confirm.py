# Video trader: level + EMA9 break; more confirmations -> bigger size. Does confirmation count predict wins?
import json,sys,collections
d=json.load(open('/home/claude/bt/a5.json')); days=sorted(d)
SL,TG,COST=float(sys.argv[1]),float(sys.argv[2]),4
def ema(xs,n):
    k=2/(n+1);o=[];e=xs[0]
    for x in xs: e=x*k+e*(1-k);o.append(e)
    return o
def rsi(xs,n=14):
    o=[50]*len(xs);g=l=0
    for i in range(1,len(xs)):
        ch=xs[i]-xs[i-1];gg,ll=max(ch,0),max(-ch,0)
        if i<=n: g+=gg/n;l+=ll/n
        else: g=(g*(n-1)+gg)/n;l=(l*(n-1)+ll)/n
        o[i]=100 if l==0 else 100-100/(1+g/l)
    return o
res=collections.defaultdict(list)
for di in range(3,len(days)):
    t=d[days[di]]; p=d[days[di-1]]
    if len(t)<60: continue
    pdh=max(b[1] for b in p);pdl=min(b[2] for b in p)
    h3=max(max(b[1] for b in d[days[j]]) for j in (di-3,di-2,di-1)); l3=min(min(b[2] for b in d[days[j]]) for j in (di-3,di-2,di-1))
    # carry prev-day bars for indicators
    bars=p[-30:]+t; off=len(p[-30:])
    C=[b[3] for b in bars]; E9=ema(C,9);E21=ema(C,21);R=rsi(C)
    hh=max(b[1] for b in t[:12]); hl=min(b[2] for b in t[:12])
    n=0;busy=-1
    for i in range(off+3,len(bars)-1):
        m=bars[i][4]
        if m>=14*60+45 or n>=3 or i<=busy: continue
        o,h,l,c,_=bars[i]
        res_lv=[pdh,h3]+([hh] if m>=615 else []); sup_lv=[pdl,l3]+([hl] if m>=615 else [])
        for side in ('PE','CE'):
            s=1 if side=='CE' else -1
            # EMA9 break this bar
            if not ((c-E9[i])*s>0 and (C[i-1]-E9[i-1])*s<=0): continue
            # level event within last 6 bars: rejection at opposite level, or break of same-side level
            rec=bars[i-6:i+1]
            if side=='PE':
                rej=any(any(b[1]>=lv-10 and b[3]<lv for b in rec) for lv in res_lv)
                brk=any(c<lv<=bars[i-1][3]+15 and c<lv for lv in sup_lv)
            else:
                rej=any(any(b[2]<=lv+10 and b[3]>lv for b in rec) for lv in sup_lv)
                brk=any(c>lv>=bars[i-1][3]-15 and c>lv for lv in res_lv)
            if not (rej or brk): continue
            conf=int((R[i]-50)*s>0 and any((R[j-1]-50)*s<=0 for j in range(i-2,i+1)))  # RSI cross 50
            conf+=int(abs(c-o)>=0.6*(h-l) and (c-o)*s>0)                               # strong candle
            conf+=int((E9[i]-E21[i])*s>0 or (E21[i]-E21[i-3])*s>0)                     # trend agrees
            conf+=int(rej and brk)                                                     # two level events
            # trade from next open
            ent=bars[i+1][0]; out=None
            for j in range(i+1,len(bars)):
                b=bars[j]
                if (ent-b[1] if s>0 else b[2]-ent)>=SL and False: pass
                adv=(ent-b[2]) if s>0 else (b[1]-ent); fav=(b[1]-ent) if s>0 else (ent-b[2])
                if adv>=SL: out=-SL;break
                if fav>=TG: out=TG;break
                if b[4]>=15*60+15: out=(b[3]-ent)*s;break
            if out is None: out=(bars[-1][3]-ent)*s
            res[min(conf,3)].append((days[di][:4],out-COST)); n+=1; busy=j; break
print(f"SL {SL} / TG {TG} index pts (cost {COST})")
allp=[]
for k in sorted(res):
    v=[x for _,x in res[k]]; allp+=v
    w=sum(x>0 for x in v)/len(v)
    print(f" conf {k}{'+' if k==3 else ' '}: {len(v):4d} trades  win {w:5.1%}  avg {sum(v)/len(v):+6.2f}  total {sum(v):+8.0f}")
print(f" all    : {len(allp):4d} trades  total {sum(allp):+.0f}")
for k in sorted(res):
    by=collections.defaultdict(float)
    for y,x in res[k]: by[y]+=x
    print(' ',k,dict((y,round(v)) for y,v in sorted(by.items())))
