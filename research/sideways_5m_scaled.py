# Sideways 5m strategy: level reject/bounce + EMA9 cross + RSI50 cross, SL=signal candle+3, TG 30, after 9:45,
# only on days where |close(d-1)-close(d-6)|/close(d-6) < 1.5%.  Cost 4 pts/trade.
import json,sys,collections
d=json.load(open('/home/claude/bt/a5.json'))
days=[k for k in sorted(d) if len(d[k])>=60]
B=[];DAY=[]
for k in days:
    for o,h,l,c,m in d[k]:
        if 555<=m<=925: B.append((o,h,l,c,m));DAY.append(k)
C=[b[3] for b in B]
E=[];e=C[0]
for c in C: e=c*0.2+e*0.8;E.append(e)
R=[50]*len(C);g=l=0
for i in range(1,len(C)):
    ch=C[i]-C[i-1];gg,ll=max(ch,0),max(-ch,0)
    if i<=14: g+=gg/14;l+=ll/14
    else: g=(g*13+gg)/14;l=(l*13+ll)/14
    R[i]=100 if l==0 else 100-100/(1+g/l)
first={};last={}
for i,k in enumerate(DAY): first.setdefault(k,i);last[k]=i
SCALE=1
FILTER=float(sys.argv[1]) if len(sys.argv)>1 else 1.5
T=[]
for di in range(6,len(days)):
    D=days[di]
    if D<'2023-01-01': continue
    pc,p6=C[last[days[di-1]]],C[last[days[di-6]]]
    if FILTER>0 and abs(pc-p6)/p6*100>=FILTER: continue
    LV=[]
    for k in range(1,6):
        a,b=first[days[di-k]],last[days[di-k]]
        LV+= [('PDH' if k==1 else 'H%d'%k,max(B[j][1] for j in range(a,b+1))),('PDL' if k==1 else 'L%d'%k,min(B[j][2] for j in range(a,b+1)))]
        if k==1:
            f=[j for j in range(a,b+1) if B[j][4]<615]
            LV+=[('Y1hH',max(B[j][1] for j in f)),('Y1hL',min(B[j][2] for j in f))]
    a,b=first[D],last[D]
    f=[j for j in range(a,b+1) if B[j][4]<615]
    hh,hl=max(B[j][1] for j in f),min(B[j][2] for j in f)
    K=B[a][0]/25000 if SCALE else 1
    n=0;busy=-1
    for i in range(a,b+1):
        o,h,l,c,m=B[i]
        if m<585 or m>870 or n>=3 or i<=busy: continue
        lv=LV+([('1hH',hh),('1hL',hl)] if m>=615 else [])
        for s in (-1,1):
            if not ((C[i]-E[i])*s>0 and any((C[j-1]-E[j-1])*s<=0 for j in (i-1,i))): continue
            if not ((R[i]-50)*s>0 and any((R[j-1]-50)*s<=0 for j in (i-2,i-1,i))): continue
            if (c-o)*s<=0: continue
            rec=[B[j] for j in range(max(a,i-8),i+1)]
            L=None
            for nm,v in lv:
                if (s<0 and any(v-12*K<=x[1]<=v+24*K for x in rec) and c<v) or (s>0 and any(v-24*K<=x[2]<=v+12*K for x in rec) and c>v): L=v;break
            if L is None:
                for nm,v in lv:
                    if (C[i]-v)*s>0 and any((B[j][3]-v)*s<=0 for j in range(i-3,i)): L=v;break
            if L is None or abs(c-L)>70*K: continue
            if i+1>b: continue
            ent=B[i+1][0]; risk=max((h-ent if s<0 else ent-l)+3*K,8*K); out=None; xi=i+1
            for j in range(i+1,b+1):
                xi=j;x=B[j];adv=ent-x[2] if s>0 else x[1]-ent;fav=x[1]-ent if s>0 else ent-x[2]
                if adv>=risk: out=-risk;break
                if fav>=30*K: out=30*K;break
                if x[4]>=915: out=(x[3]-ent)*s;break
            if out is None: out=(B[xi][3]-ent)*s
            T.append((D,"CE" if s>0 else "PE",(out-4*K)/K)); n+=1; busy=xi; break
mon=collections.OrderedDict()
for D,sd,p in T: mon.setdefault(D[:7],[]).append(p)
RS=0.65*65*2
tot=0;pos=0;yr=collections.defaultdict(float)
print(f"filter {FILTER}%  trades {len(T)}")
for m,v in mon.items():
    s=sum(v);tot+=s;pos+=s>0;yr[m[:4]]+=s
    print(f"{m} {len(v):3d}tr {sum(x>0 for x in v):3d}W  {s:+7.0f} pts  ₹{s*RS:+9,.0f}  cum ₹{tot*RS:+10,.0f}")
print("years:",{y:round(v) for y,v in yr.items()},"months+:",pos,"/",len(mon),"total pts",round(tot),"₹",round(tot*RS))
