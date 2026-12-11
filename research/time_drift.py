# Where in the day is the drift? Average NIFTY move (25k pts) per time window, conditioned on state known at window start.
import json,collections
raw={}
for f,lo,hi in (('/home/claude/bt/d3.json','0','2023-01-01'),('/home/claude/bt/a3.json','2023-01-01','9')):
    for k,v in json.load(open(f)).items():
        if lo<=k<hi: raw[k]=v
DL=sorted(k for k in raw if len(raw[k])>=100 and k>='2015')
def px(t,m):  # close of last bar starting before minute m
    b=[x for x in t if x[4]<m]; return b[-1][3] if b else t[0][0]
W=[(555,600),(600,660),(660,720),(720,780),(780,840),(840,900),(900,927)]
st=collections.defaultdict(lambda:collections.defaultdict(list))
for di in range(1,len(DL)):
    D=DL[di];t=raw[D];p=raw[DL[di-1]];K=t[0][0]/25000;pc=p[-1][3];o=t[0][0]
    per='15-22' if D<'2023' else '23-26'
    for a,b in W:
        s=px(t,a);e=px(t,b+1) if b<927 else t[-1][3]
        mv=(e-s)/K
        sofar=[x for x in t if x[4]<a]
        conds={'all':True}
        if sofar:
            conds['below open']=s<o; conds['above open']=s>o
            conds['below prev close']=s<pc; conds['above prev close']=s>pc
            hi=max(x[1] for x in sofar);lo=min(x[2] for x in sofar)
            pos=(s-lo)/max(1e-9,hi-lo)
            conds['near day low (<20%)']=pos<0.2; conds['near day high (>80%)']=pos>0.8
            mv1h=(s-px(t,a-60))/K if a>=615 else None
            if mv1h is not None:
                conds['last hr fell >40']=mv1h<-40; conds['last hr rose >40']=mv1h>40
        else:
            conds['gap down']=o<pc; conds['gap up']=o>pc
        for c,v in conds.items():
            if v: st[(a,b,c)][per].append(mv)
print(f"{'window':12} {'condition':24} | 2015-22 avg (n)      | 2023-26 avg (n)")
rows=[]
for (a,b,c),d in st.items():
    x,y=d['15-22'],d['23-26']
    if len(x)<80 or len(y)<40: continue
    ax=sum(x)/len(x);ay=sum(y)/len(y)
    rows.append((a,b,c,ax,len(x),ay,len(y)))
for a,b,c,ax,nx,ay,ny in rows:
    flag=' <==' if (ax*ay>0 and min(abs(ax),abs(ay))>=8) else ''
    print(f"{a//60}:{a%60:02d}-{b//60}:{b%60:02d}   {c:24} | {ax:+6.1f} ({nx:4})       | {ay:+6.1f} ({ny:4}){flag}")
