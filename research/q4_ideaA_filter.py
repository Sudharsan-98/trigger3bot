import json,collections
exec(open('q4_ideas.py').read().split("IDEAS=[")[0])
cl={D:[b for b in d[D] if 555<=b[4]<=925][-1][3] for D in days}
for TH in (None,1.0,1.5,2.0):
  for mode in (['trend','side'] if TH else ['all']):
    m=collections.defaultdict(list)
    for di in range(11,len(days)):
        D=days[di]
        if D<'2023-01-01':continue
        mv=abs(cl[days[di-1]]-cl[days[di-6]])/cl[days[di-6]]*100
        if TH and ((mode=='trend' and mv<TH) or (mode=='side' and mv>=TH)): continue
        t=[b for b in d[D] if 555<=b[4]<=925];p=[b for b in d[days[di-1]] if 555<=b[4]<=925]
        rng10=sum(max(b[1] for b in d[days[k]])-min(b[2] for b in d[days[k]]) for k in range(di-10,di))/10
        r=run(D,t,p,rng10,'A 1hr range break, SL mid, hold')
        if r is not None: m[D[:7]].append(r*25000/t[0][0])
    yr=collections.defaultdict(float);n=0;w=0
    for mo,v in m.items(): yr[mo[:4]]+=sum(v);n+=len(v);w+=sum(x>0 for x in v)
    pos=sum(1 for v in m.values() if sum(v)>0)
    print(f"5d move {'' if not TH else ('>=' if mode=='trend' else '<')+str(TH)+'%':8} {n:4d}tr win{w/n:5.1%}  "+'  '.join(f"{y} {v:+5.0f}" for y,v in sorted(yr.items()))+f"  total {sum(yr.values()):+6.0f}  months+ {pos}/{len(m)}  Q4: "+' '.join(f"{sum(m.get(x,[])):+.0f}" for x in ('2026-10','2026-11','2026-12')))
