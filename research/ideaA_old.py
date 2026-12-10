import json,collections
src=json.load(open('/home/claude/bt/d3.json'))
d={}
for D,bars in src.items():
    if D>='2023-01-01': continue
    g=collections.OrderedDict()
    for o,h,l,c,m in bars:
        k=555+((m-555)//5)*5
        if k in g: x=g[k];x[1]=max(x[1],h);x[2]=min(x[2],l);x[3]=c
        else: g[k]=[o,h,l,c,k]
    d[D]=list(g.values())
exec(open('q4_ideas.py').read().split("IDEAS=[")[0].split("d=json.load")[0])
days=[k for k in sorted(d) if len(d[k])>=60]
exec("def run"+open('q4_ideas.py').read().split("def run")[1].split("IDEAS=[")[0])
COST=4
cl={D:d[D][-1][3] for D in days}
for TH,mode in ((None,'all'),(1.0,'side'),(1.0,'trend'),(1.5,'side')):
    yr=collections.defaultdict(float);n=w=0
    for di in range(11,len(days)):
        D=days[di];mv=abs(cl[days[di-1]]-cl[days[di-6]])/cl[days[di-6]]*100
        if TH and ((mode=='side' and mv>=TH) or (mode=='trend' and mv<TH)): continue
        t=[b for b in d[D] if 555<=b[4]<=925];p=[b for b in d[days[di-1]] if 555<=b[4]<=925]
        rng10=sum(max(b[1] for b in d[days[k]])-min(b[2] for b in d[days[k]]) for k in range(di-10,di))/10
        r=run(D,t,p,rng10,'A 1hr range break, SL mid, hold')
        if r is not None: r*=25000/t[0][0];yr[D[:4]]+=r;n+=1;w+=r>0
    print(f"{mode} {TH}: {n}tr win {w/n:.1%} "+' '.join(f"{y}:{v:+.0f}" for y,v in sorted(yr.items()))+f" total {sum(yr.values()):+.0f}")
