import json,sys,collections,datetime as dt
sys.path.insert(0,'/tmp'); import engx as E
def load(f):
    d=json.load(open(f)); days={k:[dict(o=o,h=h,l=l,c=c,m=m) for o,h,l,c,m in v] for k,v in d.items()}
    return days, sorted(x for x in days if len(days[x])>=100)
def lv_week(days,DL,i):
    d0=dt.date.fromisoformat(DL[i]); wk=d0.isocalendar()[:2]
    prev=[x for x in DL[max(0,i-12):i] if dt.date.fromisoformat(x).isocalendar()[:2]!=wk]
    if not prev: return []
    lw=dt.date.fromisoformat(prev[-1]).isocalendar()[:2]
    ws=[x for x in prev if dt.date.fromisoformat(x).isocalendar()[:2]==lw]
    return [max(r['h'] for x in ws for r in days[x]), min(r['l'] for x in ws for r in days[x])]
def lv_round(days,DL,i):
    c=days[DL[i-1]][-1]['c']; b=int(c//500)*500; return [b-500,b,b+500,b+1000]
def lv_pdc(days,DL,i): return [days[DL[i-1]][-1]['c']]
def run(days,DL,start,end):
    Y=collections.Counter();n=0;nx=collections.Counter();px=collections.Counter()
    for m in sorted({x[:7] for x in DL if start<=x<=end}):
        if DL.index(next(x for x in DL if x.startswith(m)))<21: continue
        tr,c,_=E.run_month(days,DL,m); Y[m[:4]]+=c; n+=len(tr)
        for t in tr:
            if t['nm'].startswith('x'): nx[t['nm']]+=1; px[t['nm']]+=(t['pts']/t['k']-10)/2
    return n,round(sum(Y.values())),{k:round(v) for k,v in sorted(Y.items())},dict(nx),{k:round(v) for k,v in px.items()}
sets=[('a3','/home/claude/bt/a3.json','2023-01','2026-12'),('d3','/home/claude/bt/d3.json','2015-03','2023-02')]
data={n:load(f) for n,f,_,_ in sets}
for lab,fn,modes in [('base',None,['']),('week',lv_week,['rej','brk','bnc']),('round',lv_round,['rej','brk','bnc']),('pdc',lv_pdc,['rej','brk','bnc'])]:
    for md in modes:
        E.XMODE=md; E.XLEV=fn or (lambda *a:[])
        out=[]
        for n,f,a,b in sets:
            days,DL=data[n]; out.append(f"{n}: {run(days,DL,a,b)}")
        print(lab,md,'|',' || '.join(out),flush=True)
